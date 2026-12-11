/* ENDO-TWIN NEXUS V11.0 — ESP32-S3 BLE GATT Wireless Wearable Firmware
   Implements standard Bluetooth SIG GATT profiles and custom low-latency telemetry
   for wireless, low-power continuous physiological twin synchronization.

   GATT SERVICES & CHARACTERISTICS:
     1. Heart Rate Service (UUID: 0x180D)
        - Heart Rate Measurement (UUID: 0x2A37) [Notify]
     2. Environmental Sensing Service (UUID: 0x181A)
        - Temperature (UUID: 0x2A6E) [Read, Notify]
        - Humidity (UUID: 0x2A6F) [Read, Notify]
        - Pressure (UUID: 0x2A6D) [Read, Notify]
     3. ENDO-TWIN Proprietary Diagnostic Service (UUID: 4e455855-532d-454e-444f-5457494e0000)
        - Fast Telemetry Stream (UUID: 4e455855-532d-454e-444f-5457494e0001) [Notify]
        - Command & Calibration (UUID: 4e455855-532d-454e-444f-5457494e0002) [Write]

   PIN MAP (Adafruit Feather ESP32-S3):
     MAX30102 Optical PPG: I2C 0x57 (SDA=GPIO8, SCL=GPIO9)
     GSR / EDA: GPIO5
     DS18B20 Skin Temp: GPIO6 (OneWire + 4.7k pull-up to 3.3V)
     Status LED: LED_BUILTIN
   I2C SENSORS:
     MAX30102: 0x57 (50 Hz hardware-averaged optical PPG + adaptive LED gain)
     MPU6050:  0x68 / 0x69
     BMP280/BME280: 0x76 / 0x77 (Ambient Temp, Humidity, Pressure)
     BH1750:   0x23 / 0x5C (Circadian Ambient Illuminance Lux)
*/

#include <Arduino.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <BH1750.h>
#include <Adafruit_BMP280.h>
#include <Adafruit_BME280.h>
#include "MAX30105.h"
#include <math.h>

// PIN CONFIG
static constexpr uint8_t I2C_SDA_PIN = 8;
static constexpr uint8_t I2C_SCL_PIN = 9;
static constexpr uint8_t GSR_PIN = 5;
static constexpr uint8_t ONE_WIRE_BUS = 6;
#ifdef LED_BUILTIN
static constexpr uint8_t STATUS_LED_PIN = LED_BUILTIN;
#else
static constexpr uint8_t STATUS_LED_PIN = 2;
#endif

// TIMING CONSTANTS
// Internal MAX30102 FIFO runs at 200 Hz / 4-sample avg = exact 50 Hz (20 ms/sample).
// BLE notifies at 25 Hz (40 ms) so notifications NEVER outrun Android BLE connection intervals
// or build FIFO lag, leaving clean radio quiet gaps for fast DS18B20 1-Wire conversions.
static constexpr uint32_t BLE_NOTIFY_PERIOD_MS = 40;   // 25 Hz zero-backlog BLE stream
static constexpr uint32_t ENV_PERIOD_MS = 1000;
static constexpr uint32_t SENSOR_RETRY_MS = 4000;
static constexpr uint32_t LED_AUTOGAIN_MS = 1500;      // Gentle auto-gain cooldown (never starves beats)
static constexpr uint32_t PPG_STALL_RESET_MS = 1500;   // Auto-recover MAX30102 if FIFO stalls
static constexpr uint8_t DS18B20_TARGET_BITS = 11;     // 0.125 C precision, ~375 ms conversion
static constexpr uint32_t TEMP_MIN_WAIT_MS = 200;      // Prevents premature noise bit read
static constexpr uint32_t TEMP_MAX_WAIT_MS = 820;      // Clone-safe ceiling (even 12-bit 750ms)

// BLE SERVICE & CHARACTERISTIC UUIDs
#define DEVICE_NAME "ENDO-TWIN-BLE"
#define SERVICE_HR_UUID BLEUUID((uint16_t)0x180D)
#define CHAR_HR_MEAS_UUID BLEUUID((uint16_t)0x2A37)

#define SERVICE_ENV_UUID BLEUUID((uint16_t)0x181A)
#define CHAR_TEMP_UUID BLEUUID((uint16_t)0x2A6E)
#define CHAR_HUM_UUID BLEUUID((uint16_t)0x2A6F)
#define CHAR_PRESS_UUID BLEUUID((uint16_t)0x2A6D)

#define SERVICE_NEXUS_UUID "4e455855-532d-454e-444f-5457494e0000"
#define CHAR_TELEMETRY_UUID "4e455855-532d-454e-444f-5457494e0001"
#define CHAR_COMMAND_UUID "4e455855-532d-454e-444f-5457494e0002"

// Status flag bits in NexusPacket::status_flags
static constexpr uint16_t FLAG_MPU_OK         = 0x0001;
static constexpr uint16_t FLAG_ENV_OK         = 0x0002;
static constexpr uint16_t FLAG_LIGHT_OK       = 0x0004;
static constexpr uint16_t FLAG_FINGER_PRESENT = 0x0008;
static constexpr uint16_t FLAG_PPG_AC_CENTER  = 0x0010; // ppg_raw = 32768 + 4 * upright AC
static constexpr uint16_t FLAG_PPG_HR_LOCKED  = 0x0020; // Firmware periodic pulse locked

// SENSORS
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature tempSensor(&oneWire);
Adafruit_MPU6050 mpu;
Adafruit_BMP280 bmp(&Wire);
Adafruit_BME280 bme;
BH1750 lightMeter;
MAX30105 max30102;

bool ppgOK = false;
uint32_t irValue = 0, redValue = 0;
uint8_t irLedLevel = 0x3F;
bool mpuOK = false;
bool bmeOK = false;
bool bmpOK = false;
bool lightOK = false;

// Cached DS18B20 state (skips slow 64-bit ROM search on every reading!)
bool tempOK = false;
bool tempParasite = false;
bool tempPending = false;
DeviceAddress skinTempAddr = {0};
uint8_t tempActualBits = DS18B20_TARGET_BITS;
uint32_t tempReqStartedMs = 0;
uint8_t tempFailCount = 0;
float current_skin_temp = NAN;

// Environmental Telemetry
float current_room_temp = NAN;
float current_humidity = NAN;
float current_pressure = NAN;
float current_lux = NAN;

// BLE SERVER & CHARACTERISTICS
BLEServer* pServer = nullptr;
BLECharacteristic* pHrChar = nullptr;
BLECharacteristic* pTempChar = nullptr;
BLECharacteristic* pHumChar = nullptr;
BLECharacteristic* pPressChar = nullptr;
BLECharacteristic* pTelemChar = nullptr;
BLECharacteristic* pCmdChar = nullptr;

BLE2902* pHrCccd = nullptr;
BLE2902* pTempCccd = nullptr;
BLE2902* pHumCccd = nullptr;
BLE2902* pPressCccd = nullptr;
BLE2902* pTelemCccd = nullptr;

volatile bool deviceConnected = false;
bool oldDeviceConnected = false;

// TELEMETRY PACKET STRUCT (Packed 29 bytes — matches Android EndoTwinBleClient & Python ble_reader)
struct __attribute__((packed)) NexusPacket {
  uint32_t timestamp_ms;
  uint16_t ppg_raw;
  uint16_t gsr_raw;
  int16_t skin_temp_centi;  // 0.01 deg C (DS18B20)
  int16_t room_temp_centi;  // 0.01 deg C (BME280/BMP280)
  uint16_t humidity_centi;  // 0.01 % (BME280)
  uint16_t pressure_deci;   // 0.1 hPa (BME280/BMP280)
  uint16_t lux_val;         // Ambient lux (BH1750)
  int16_t accel_x;          // MPU6050 (0.01 m/s^2)
  int16_t accel_y;
  int16_t accel_z;
  uint8_t heart_rate_bpm;
  uint16_t rr_interval_ms;
  uint16_t status_flags;
};
static_assert(sizeof(NexusPacket) == 29, "NexusPacket must be exactly 29 bytes");

// ---------------------------------------------------------------------------
// 2nd-Order Direct-Form-I Biquad Filter
// ---------------------------------------------------------------------------
struct BiquadFilter {
  float b0, b1, b2, a1, a2;
  float x1 = 0.0f, x2 = 0.0f, y1 = 0.0f, y2 = 0.0f;

  void reset() {
    x1 = x2 = y1 = y2 = 0.0f;
  }

  float step(float x) {
    float y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
    x2 = x1;
    x1 = x;
    y2 = y1;
    y1 = y;
    return y;
  }
};

// ---------------------------------------------------------------------------
// HIGH-ACCURACY 50 Hz OPTICAL PPG ENGINE (ZERO FAKE / HARDCODED BPM)
// 4th-order Butterworth HPF (0.72 Hz, -35 dB @ 0.25 Hz respiration) +
// 2nd-order Butterworth LPF (3.80 Hz) + 5.0 s Pearson Autocorrelation with
// subharmonic guard (T/2, T/3) + 2nd-harmonic periodicity gate (r[2T]) +
// parabolic-interpolated autocorrelation-assisted refractory systolic peaks.
// ---------------------------------------------------------------------------
struct PpgBeatDetector {
  static constexpr float FS_HZ = 50.0f;
  static constexpr int BUF_LEN = 250;        // 5.0 s at 50 Hz
  static constexpr int MIN_EVAL_SAMPLES = 120; // 2.4 s before first HR lock
  static constexpr int EVAL_STRIDE = 10;     // Re-evaluate every 200 ms (5 Hz)
  static constexpr float MIN_P2P_COUNTS = 8.0f;

  // 4th-order Butterworth HPF @ 0.72 Hz (fs=50 Hz): Q1=0.5412, Q2=1.3066
  BiquadFilter hp1 = { 0.9210672f, -1.8421345f, 0.9210672f, -1.8383593f, 0.8459096f };
  BiquadFilter hp2 = { 0.9646016f, -1.9292033f, 0.9646016f, -1.9252497f, 0.9331569f };
  // 2nd-order Butterworth LPF @ 3.80 Hz (fs=50 Hz): Q=0.7071
  BiquadFilter lp  = { 0.0422136f,  0.0844271f, 0.0422136f, -1.3406116f, 0.5094658f };

  bool fingerPresent = false;
  bool pendingDcSnap = false;
  float irDc = 0.0f;
  float prevIr = 0.0f;
  uint8_t settleSamples = 0;

  float buf[BUF_LEN];
  int bufIdx = 0;
  int bufCount = 0;
  int sinceEval = 0;
  uint32_t sampleCount = 0;
  uint32_t lastValidSample = 0;

  float hrHist[5] = {0};
  uint8_t hrHistIdx = 0;
  uint8_t hrHistCount = 0;
  uint8_t validStreak = 0;

  float bandpassSig = 0.0f;
  float liveP2p = 0.0f;
  float liveConf = 0.0f;
  uint8_t liveHrBpm = 0;
  uint16_t liveRrMs = 0;

  void resetAll() {
    fingerPresent = false;
    pendingDcSnap = false;
    irDc = 0.0f;
    prevIr = 0.0f;
    settleSamples = 0;
    hp1.reset();
    hp2.reset();
    lp.reset();
    bufIdx = 0;
    bufCount = 0;
    sinceEval = 0;
    hrHistIdx = 0;
    hrHistCount = 0;
    validStreak = 0;
    bandpassSig = 0.0f;
    liveP2p = 0.0f;
    liveConf = 0.0f;
    liveHrBpm = 0;
    liveRrMs = 0;
  }

  void notifyLedStepChange() {
    // Non-destructive LED auto-gain step: snap DC cleanly on next sample without wiping HR history
    pendingDcSnap = true;
  }

  static float medianFloat(const float* arr, int n) {
    float tmp[16];
    if (n > 16) n = 16;
    for (int i = 0; i < n; ++i) tmp[i] = arr[i];
    for (int i = 1; i < n; ++i) {
      float key = tmp[i];
      int j = i - 1;
      while (j >= 0 && tmp[j] > key) {
        tmp[j + 1] = tmp[j];
        --j;
      }
      tmp[j + 1] = key;
    }
    return tmp[n / 2];
  }

  static float pearsonLag(const float* x, int n, int lag) {
    int m = n - lag;
    if (m <= 8) return 0.0f;
    float meanA = 0.0f, meanB = 0.0f;
    for (int i = 0; i < m; ++i) {
      meanA += x[i];
      meanB += x[i + lag];
    }
    meanA /= (float)m;
    meanB /= (float)m;
    float num = 0.0f, denA = 0.0f, denB = 0.0f;
    for (int i = 0; i < m; ++i) {
      float da = x[i] - meanA;
      float db = x[i + lag] - meanB;
      num += da * db;
      denA += da * da;
      denB += db * db;
    }
    float den = sqrtf(denA * denB);
    return (den > 1e-6f) ? (num / den) : 0.0f;
  }

  void pushSample(uint32_t rawIr, uint32_t /*tsMs*/) {
    sampleCount++;

    // Finger hysteresis: ON >= 8,000, OFF < 5,000 (supports darker skin & light touch, zero fake BPM on lift)
    if (!fingerPresent) {
      if (rawIr >= 8000UL) {
        resetAll();
        fingerPresent = true;
        irDc = (float)rawIr;
        prevIr = (float)rawIr;
        settleSamples = 15; // 0.30 s fast settle
      }
      return;
    }

    if (rawIr < 5000UL) {
      resetAll();
      return;
    }

    float irF = (float)rawIr;
    if (pendingDcSnap) {
      irDc = irF;
      prevIr = irF;
      hp1.reset();
      hp2.reset();
      lp.reset();
      settleSamples = 12;
      pendingDcSnap = false;
      bandpassSig = 0.0f;
      return;
    }

    float step = fabsf(irF - prevIr);
    prevIr = irF;

    // Motion / pressure step guard: prevents sudden finger shifts from ringing biquad filters
    if (step > fmaxf(irDc * 0.06f, 2500.0f)) {
      irDc = irF;
      hp1.reset();
      hp2.reset();
      lp.reset();
      settleSamples = 15;
      bufIdx = 0;
      bufCount = 0;
      sinceEval = 0;
      bandpassSig = 0.0f;
      return;
    }

    if (settleSamples > 0) {
      irDc = 0.65f * irDc + 0.35f * irF;
      settleSamples--;
      bandpassSig = 0.0f;
      return;
    }

    // Track slow DC baseline; invert optical IR so arterial systole is POSITIVE UP
    irDc = 0.985f * irDc + 0.015f * irF;
    float ac = -(irF - irDc);
    float y = lp.step(hp2.step(hp1.step(ac)));
    bandpassSig = y;

    buf[bufIdx] = y;
    bufIdx = (bufIdx + 1) % BUF_LEN;
    if (bufCount < BUF_LEN) bufCount++;
    sinceEval++;

    if (bufCount >= MIN_EVAL_SAMPLES && sinceEval >= EVAL_STRIDE) {
      sinceEval = 0;
      evaluateWindow();
    }
  }

  void evaluateWindow() {
    float x[BUF_LEN];
    int total = bufCount;
    if (total < BUF_LEN) {
      for (int i = 0; i < total; ++i) x[i] = buf[i];
    } else {
      int tail = BUF_LEN - bufIdx;
      for (int i = 0; i < tail; ++i) x[i] = buf[bufIdx + i];
      for (int i = 0; i < bufIdx; ++i) x[tail + i] = buf[i];
    }

    // Drop initial 0.4 s filter startup transient while buffer is still filling
    int offset = 0;
    if (total < BUF_LEN && total > 110) {
      offset = 20;
    }
    const float* xs = x + offset;
    int n = total - offset;
    if (n < 90) return;

    float mean = 0.0f;
    for (int i = 0; i < n; ++i) mean += xs[i];
    mean /= (float)n;

    float xc[BUF_LEN];
    float xmin = 1e30f, xmax = -1e30f, energy = 0.0f;
    for (int i = 0; i < n; ++i) {
      float v = xs[i] - mean;
      xc[i] = v;
      if (v < xmin) xmin = v;
      if (v > xmax) xmax = v;
      energy += v * v;
    }

    float p2p = xmax - xmin;
    liveP2p = p2p;
    if (p2p < MIN_P2P_COUNTS || energy < 1e-3f) {
      liveConf = 0.0f;
      validStreak = 0;
      if (sampleCount - lastValidSample > (uint32_t)(FS_HZ * 4.0f)) {
        liveHrBpm = 0;
        liveRrMs = 0;
        hrHistCount = 0;
      }
      return;
    }

    // 1. Pearson autocorrelation over physiological lags (42..195 BPM -> lags 15..71 at 50 Hz)
    const int lo = 15;
    int hi = (int)(FS_HZ * 60.0f / 42.0f);
    if (hi > n - 6) hi = n - 6;
    if (hi <= lo + 2) return;

    float r[80];
    for (int i = 0; i < 80; ++i) r[i] = 0.0f;
    for (int lag = lo - 1; lag <= hi + 1; ++lag) {
      r[lag] = pearsonLag(xc, n, lag);
    }

    int peaks[32];
    int numPeaks = 0;
    for (int lag = lo; lag <= hi; ++lag) {
      if (r[lag] >= r[lag - 1] && r[lag] > r[lag + 1] && r[lag] >= 0.35f) {
        if (numPeaks < 32) peaks[numPeaks++] = lag;
      }
    }

    auto interpLag = [&](int l, float& outLag, float& outConf) {
      float a = r[l - 1], b = r[l], c = r[l + 1];
      float d = a - 2.0f * b + c;
      float delta = (fabsf(d) > 1e-6f) ? (0.5f * (a - c) / d) : 0.0f;
      delta = fmaxf(-1.0f, fminf(1.0f, delta));
      outLag = (float)l + delta;
      outConf = b;
    };

    float autoHr = 0.0f;
    float autoConf = 0.0f;
    float bestLagF = 0.0f;
    bool harmonicOk = false;

    if (numPeaks > 0) {
      int bestLag = peaks[0];
      for (int i = 1; i < numPeaks; ++i) {
        if (r[peaks[i]] > r[bestLag]) bestLag = peaks[i];
      }
      interpLag(bestLag, bestLagF, autoConf);

      // Subharmonic guard: promote lag/2 or lag/3 if autocorrelation locked onto a multiple of T
      for (int div = 2; div <= 3; ++div) {
        float sub = bestLagF / (float)div;
        if (sub < (float)lo) continue;
        float tol = fmaxf(2.0f, 0.16f * sub);
        int bestSub = -1;
        for (int i = 0; i < numPeaks; ++i) {
          if (fabsf((float)peaks[i] - sub) <= tol) {
            if (bestSub < 0 || r[peaks[i]] > r[bestSub]) bestSub = peaks[i];
          }
        }
        if (bestSub >= 0) {
          float subLagF = 0.0f, subConf = 0.0f;
          interpLag(bestSub, subLagF, subConf);
          float candHr = 60.0f * FS_HZ / bestLagF;
          float req = (candHr < 55.0f) ? 0.45f : 0.65f;
          if (subConf >= fmaxf(0.35f, req * autoConf)) {
            bestLagF = subLagF;
            autoConf = subConf;
          }
        }
      }
      autoHr = 60.0f * FS_HZ / bestLagF;

      // 2nd-harmonic periodicity gate (rejects bandpassed white/pink noise!)
      int lag2 = (int)lroundf(2.0f * bestLagF);
      if (lag2 < n - 12) {
        float r2Max = -1.0f;
        int l2Lo = (lag2 - 3 > lo) ? (lag2 - 3) : lo;
        int l2Hi = (lag2 + 3 < n - 9) ? (lag2 + 3) : (n - 9);
        for (int l2 = l2Lo; l2 <= l2Hi; ++l2) {
          float val = pearsonLag(xc, n, l2);
          if (val > r2Max) r2Max = val;
        }
        harmonicOk = (r2Max >= 0.44f);
      } else {
        harmonicOk = (autoConf >= 0.68f);
      }
    }

    // 2. Parabolic-interpolated autocorrelation-assisted refractory systolic peak detector
    float sd = sqrtf(energy / (float)n);
    float thresh = 0.35f * sd;
    int minDist = (autoConf >= 0.40f && bestLagF > 0.0f)
                      ? (int)lroundf(fmaxf(FS_HZ * 0.28f, 0.60f * bestLagF))
                      : (int)(FS_HZ * 0.32f);

    int pIdx[24];
    int pCnt = 0;
    for (int i = 1; i < n - 1; ++i) {
      if (xc[i] > thresh && xc[i] >= xc[i - 1] && xc[i] > xc[i + 1]) {
        if (pCnt == 0 || (i - pIdx[pCnt - 1]) >= minDist) {
          if (pCnt < 24) pIdx[pCnt++] = i;
        } else if (xc[i] > xc[pIdx[pCnt - 1]]) {
          pIdx[pCnt - 1] = i;
        }
      }
    }

    float peakHr = 0.0f;
    float ibiCv = 1.0f;
    if (pCnt >= 3) {
      float pSub[24];
      for (int k = 0; k < pCnt; ++k) {
        int i = pIdx[k];
        float a = xc[i - 1], b = xc[i], c = xc[i + 1];
        float d = a - 2.0f * b + c;
        float delta = (fabsf(d) > 1e-6f) ? (0.5f * (a - c) / d) : 0.0f;
        delta = fmaxf(-0.5f, fminf(0.5f, delta));
        pSub[k] = (float)i + delta;
      }

      float ibis[16];
      int ibiCnt = 0;
      for (int k = 1; k < pCnt && ibiCnt < 16; ++k) {
        float dtMs = (pSub[k] - pSub[k - 1]) * (1000.0f / FS_HZ);
        if (dtMs >= 290.0f && dtMs <= 1500.0f) {
          ibis[ibiCnt++] = dtMs;
        }
      }
      if (ibiCnt >= 2) {
        float med = medianFloat(ibis, ibiCnt);
        float clean[16];
        int cleanCnt = 0;
        float sum = 0.0f;
        for (int k = 0; k < ibiCnt; ++k) {
          if (fabsf(ibis[k] - med) <= 0.20f * med) {
            clean[cleanCnt++] = ibis[k];
            sum += ibis[k];
          }
        }
        if (cleanCnt >= 2) {
          float medClean = medianFloat(clean, cleanCnt);
          float meanClean = sum / (float)cleanCnt;
          float var = 0.0f;
          for (int k = 0; k < cleanCnt; ++k) {
            float df = clean[k] - meanClean;
            var += df * df;
          }
          ibiCv = sqrtf(var / (float)cleanCnt) / fmaxf(meanClean, 1.0f);
          peakHr = 60000.0f / medClean;
        }
      }
    }

    liveConf = harmonicOk ? autoConf : (autoConf * 0.45f);

    // 3. Cross-verification & fusion (eliminates 2x dicrotic double-counting & noise locks)
    float candHr = 0.0f;
    if (autoConf >= 0.52f && harmonicOk && autoHr > 0.0f) {
      if (peakHr > 0.0f && fabsf(peakHr - autoHr) <= 0.12f * autoHr && ibiCv <= 0.18f) {
        candHr = 0.60f * peakHr + 0.40f * autoHr;
      } else if (autoConf >= 0.72f) {
        candHr = autoHr;
      }
    }

    if (candHr >= 40.0f && candHr <= 195.0f) {
      validStreak++;
      lastValidSample = sampleCount;
      hrHist[hrHistIdx] = candHr;
      hrHistIdx = (hrHistIdx + 1) % 5;
      if (hrHistCount < 5) hrHistCount++;

      if (validStreak >= 3 || liveHrBpm > 0) {
        float medHr = medianFloat(hrHist, hrHistCount);
        float smoothHr = (liveHrBpm == 0) ? medHr : (0.60f * (float)liveHrBpm + 0.40f * medHr);
        liveHrBpm = (uint8_t)constrain((int)lroundf(smoothHr), 40, 195);
        liveRrMs = (uint16_t)lroundf(60000.0f / (float)liveHrBpm);
      }
    } else {
      validStreak = 0;
      if (sampleCount - lastValidSample > (uint32_t)(FS_HZ * 4.0f)) {
        liveHrBpm = 0;
        liveRrMs = 0;
        hrHistCount = 0;
        hrHistIdx = 0;
      }
    }
  }
};

PpgBeatDetector ppgDetector;

// ---------------------------------------------------------------------------
// BLE CALLBACKS
// ---------------------------------------------------------------------------
class ServerCallbacks : public BLEServerCallbacks {
  void onConnect(BLEServer* pServer) override {
    deviceConnected = true;
    digitalWrite(STATUS_LED_PIN, HIGH);
  }

  void onDisconnect(BLEServer* pServer) override {
    deviceConnected = false;
    digitalWrite(STATUS_LED_PIN, LOW);
  }
};

class CommandCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* pCharacteristic) override {
    String rxValue = pCharacteristic->getValue();
    if (rxValue.length() > 0) {
      Serial.print("[BLE CMD] Received: ");
      Serial.println(rxValue.c_str());
      if (rxValue == "PING") {
        Serial.println("[BLE] PONG");
      }
    }
  }
};

// ---------------------------------------------------------------------------
// SENSOR INITIALIZATION & BLE-RESILIENT 1-WIRE HELPERS
// ---------------------------------------------------------------------------
static bool probeI2C(uint8_t address) {
  Wire.beginTransmission(address);
  return Wire.endTransmission() == 0;
}

static bool startTempConversionVerified() {
  // Retry 1-Wire reset up to 3x in case BLE radio ISR collides with presence pulse
  for (uint8_t attempt = 0; attempt < 3; ++attempt) {
    if (oneWire.reset()) {
      oneWire.skip();       // 0xCC (2-byte command — minimal exposure to BLE interrupts)
      oneWire.write(0x44, tempParasite ? 1 : 0); // STARTCONVO
      tempPending = true;
      tempReqStartedMs = millis();
      return true;
    }
    delayMicroseconds(150);
  }
  return false;
}

static void setupTemperature() {
  tempSensor.begin();
  tempSensor.setWaitForConversion(false);
  tempOK = false;
  tempPending = false;

  if (tempSensor.getDeviceCount() > 0 && tempSensor.getAddress(skinTempAddr, 0)) {
    tempParasite = tempSensor.isParasitePowerMode();
    tempSensor.setResolution(skinTempAddr, DS18B20_TARGET_BITS);
    tempActualBits = tempSensor.getResolution(skinTempAddr);
    if (tempActualBits < 9 || tempActualBits > 12) tempActualBits = 12;
    tempOK = true;
    tempFailCount = 0;
    startTempConversionVerified();
    Serial.print("[BLE] DS18B20 OK (");
    Serial.print(tempActualBits);
    Serial.print("-bit, parasite=");
    Serial.print(tempParasite ? "YES" : "NO");
    Serial.println(")");
  } else {
    Serial.println("[BLE] DS18B20 not found on GPIO6 (will retry)");
  }
}

static void serviceTemperature() {
  uint32_t now = millis();
  if (!tempOK) return;

  if (!tempPending) {
    startTempConversionVerified();
    return;
  }

  uint32_t elapsed = now - tempReqStartedMs;
  bool ready = false;
  if (tempParasite) {
    uint32_t waitMs = tempSensor.millisToWaitForConversion(tempActualBits) + 25;
    ready = (elapsed >= waitMs);
  } else {
    // Non-parasite: check isConversionComplete() (works for genuine 11-bit ~350ms AND 12-bit clones ~700ms!)
    if (elapsed >= TEMP_MAX_WAIT_MS) {
      ready = true;
    } else if (elapsed >= TEMP_MIN_WAIT_MS && tempSensor.isConversionComplete() && tempSensor.isConversionComplete()) {
      ready = true;
    }
  }

  if (!ready) return;

  tempPending = false;
  // Direct cached-address read with 2x CRC retry — ZERO 64-bit ROM search!
  float t = tempSensor.getTempC(skinTempAddr, 2);
  bool valid = (t != DEVICE_DISCONNECTED_C) && isfinite(t) && (t > 5.0f) && (t < 65.0f) && (fabsf(t - 85.0f) > 0.01f);

  if (valid) {
    current_skin_temp = t;
    tempFailCount = 0;
    // Keep standard SIG Temperature characteristic value fresh for any GATT reader
    if (pTempChar) {
      int16_t t_centi = (int16_t)lroundf(current_skin_temp * 100.0f);
      pTempChar->setValue((uint8_t*)&t_centi, 2);
      if (deviceConnected && pTempCccd && pTempCccd->getNotifications()) {
        pTempChar->notify();
      }
    }
  } else {
    tempFailCount++;
    if (tempFailCount >= 4) {
      current_skin_temp = NAN;
      tempOK = false; // Trigger clean bus re-discovery on next retry window
    }
  }

  // Immediately kick off next conversion so DS18B20 runs continuously back-to-back
  if (tempOK) {
    startTempConversionVerified();
  }
}

static bool readMax30102Reg8(uint8_t reg, uint8_t& out) {
  Wire.beginTransmission((uint8_t)0x57);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((uint8_t)0x57, (uint8_t)1) != 1) return false;
  out = (uint8_t)Wire.read();
  return true;
}

static void setupMAX30102() {
  if (probeI2C(0x57) && max30102.begin(Wire, 100000L, 0x57)) {
    Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
    Wire.setClock(100000L);
    Wire.setTimeOut(25);
    ppgOK = true;
    irLedLevel = 0x3F; // ~12.6 mA balanced optical drive across skin tones
    // 200 Hz / 4-sample avg = exact 50 Hz FIFO output; adcRange=16384 prevents 18-bit saturation
    max30102.setup(irLedLevel, 4, 2, 200, 411, 16384);
    max30102.setPulseAmplitudeRed(irLedLevel);
    max30102.setPulseAmplitudeIR(irLedLevel);
    max30102.setPulseAmplitudeGreen(0);
    max30102.clearFIFO();
    ppgDetector.resetAll();
    Serial.println("[BLE] MAX30102 OK (0x57, 50 Hz avg-4, 16384 nA range, direct 32-sample FIFO)");
  } else {
    ppgOK = false;
    Serial.println("[BLE] MAX30102 not found on I2C 0x57");
  }
}

// Direct 32-sample hardware FIFO drain (bypasses SparkFun STORAGE_SIZE=4 silent overflow
// and rejects incomplete I2C reads that would otherwise inject 0x3FFFF glitch spikes)
static uint8_t drainMax30102Fifo(uint32_t nowMs) {
  uint8_t wrPtr = 0, rdPtr = 0;
  if (!readMax30102Reg8(0x04, wrPtr) || !readMax30102Reg8(0x06, rdPtr)) {
    return 0;
  }
  uint8_t numSamples = (uint8_t)((wrPtr - rdPtr) & 0x1F);
  if (numSamples == 0) return 0;

  uint32_t baseTs = (nowMs > (uint32_t)(numSamples - 1) * 20UL)
                        ? (nowMs - (uint32_t)(numSamples - 1) * 20UL)
                        : nowMs;
  uint8_t processed = 0;

  while (processed < numSamples) {
    uint8_t chunk = (uint8_t)((numSamples - processed) > 4 ? 4 : (numSamples - processed));
    uint8_t bytesToRead = (uint8_t)(chunk * 6); // 3 bytes Red + 3 bytes IR per sample

    Wire.beginTransmission((uint8_t)0x57);
    Wire.write((uint8_t)0x07); // FIFO_DATA
    if (Wire.endTransmission(false) != 0) break;

    uint8_t got = (uint8_t)Wire.requestFrom((uint8_t)0x57, bytesToRead);
    if (got != bytesToRead) {
      while (Wire.available()) Wire.read();
      break;
    }

    for (uint8_t i = 0; i < chunk; ++i) {
      uint32_t r0 = (uint32_t)Wire.read();
      uint32_t r1 = (uint32_t)Wire.read();
      uint32_t r2 = (uint32_t)Wire.read();
      uint32_t i0 = (uint32_t)Wire.read();
      uint32_t i1 = (uint32_t)Wire.read();
      uint32_t i2 = (uint32_t)Wire.read();

      uint32_t redSample = ((r0 << 16) | (r1 << 8) | r2) & 0x3FFFFUL;
      uint32_t irSample  = ((i0 << 16) | (i1 << 8) | i2) & 0x3FFFFUL;

      // Reject I2C bus-stuck 0x3FFFF glitch if previous reading was nowhere near saturation
      if (irSample == 0x3FFFFUL && irValue < 220000UL) {
        processed++;
        continue;
      }

      redValue = redSample;
      irValue = irSample;
      uint32_t sampleTs = baseTs + (uint32_t)processed * 20UL;
      ppgDetector.pushSample(irValue, sampleTs);
      processed++;
    }
  }
  return processed;
}

static void setupEnvSensors() {
  if (!mpuOK && (mpu.begin(0x68, &Wire) || mpu.begin(0x69, &Wire))) {
    mpuOK = true;
    mpu.setAccelerometerRange(MPU6050_RANGE_4_G);
    mpu.setGyroRange(MPU6050_RANGE_500_DEG);
    mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
    Serial.println("[BLE] MPU6050 OK");
  }

  if (!bmeOK && !bmpOK) {
    if (bme.begin(0x76, &Wire) || bme.begin(0x77, &Wire)) {
      bmeOK = true;
      bme.setSampling(Adafruit_BME280::MODE_NORMAL,
                      Adafruit_BME280::SAMPLING_X2,
                      Adafruit_BME280::SAMPLING_X4,
                      Adafruit_BME280::SAMPLING_X1,
                      Adafruit_BME280::FILTER_X4,
                      Adafruit_BME280::STANDBY_MS_125);
      Serial.println("[BLE] BME280 OK");
    } else if (bmp.begin(0x76) || bmp.begin(0x77)) {
      bmpOK = true;
      bmp.setSampling(Adafruit_BMP280::MODE_NORMAL,
                      Adafruit_BMP280::SAMPLING_X2,
                      Adafruit_BMP280::SAMPLING_X4,
                      Adafruit_BMP280::FILTER_X4,
                      Adafruit_BMP280::STANDBY_MS_125);
      Serial.println("[BLE] BMP280 OK");
    }
  }

  if (!lightOK && (lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE, 0x23, &Wire) ||
                   lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE, 0x5C, &Wire))) {
    lightOK = true;
    Serial.println("[BLE] BH1750 OK");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  pinMode(GSR_PIN, INPUT);

#if defined(PIN_I2C_POWER)
  pinMode(PIN_I2C_POWER, OUTPUT);
  digitalWrite(PIN_I2C_POWER, HIGH);
  delay(25);
#endif

  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  Wire.setClock(100000L);
  Wire.setTimeOut(25);

  setupTemperature();
  setupMAX30102();
  setupEnvSensors();

  // Initialize BLE with 128-byte MTU support for 29-byte NexusPacket
  BLEDevice::init(DEVICE_NAME);
  BLEDevice::setMTU(128);
  pServer = BLEDevice::createServer();
  pServer->setCallbacks(new ServerCallbacks());

  // 1. Heart Rate Service
  BLEService* pHrService = pServer->createService(SERVICE_HR_UUID);
  pHrChar = pHrService->createCharacteristic(
    CHAR_HR_MEAS_UUID,
    BLECharacteristic::PROPERTY_NOTIFY
  );
  pHrCccd = new BLE2902();
  pHrChar->addDescriptor(pHrCccd);
  pHrService->start();

  // 2. Environmental Sensing Service (Standard Temperature, Humidity & Pressure)
  BLEService* pEnvService = pServer->createService(SERVICE_ENV_UUID);
  pTempChar = pEnvService->createCharacteristic(
    CHAR_TEMP_UUID,
    BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY
  );
  pTempCccd = new BLE2902();
  pTempChar->addDescriptor(pTempCccd);

  pHumChar = pEnvService->createCharacteristic(
    CHAR_HUM_UUID,
    BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY
  );
  pHumCccd = new BLE2902();
  pHumChar->addDescriptor(pHumCccd);

  pPressChar = pEnvService->createCharacteristic(
    CHAR_PRESS_UUID,
    BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY
  );
  pPressCccd = new BLE2902();
  pPressChar->addDescriptor(pPressCccd);
  pEnvService->start();

  // 3. Proprietary Nexus Fast Telemetry Service
  BLEService* pNexusService = pServer->createService(SERVICE_NEXUS_UUID);
  pTelemChar = pNexusService->createCharacteristic(
    CHAR_TELEMETRY_UUID,
    BLECharacteristic::PROPERTY_NOTIFY
  );
  pTelemCccd = new BLE2902();
  pTelemChar->addDescriptor(pTelemCccd);

  pCmdChar = pNexusService->createCharacteristic(
    CHAR_COMMAND_UUID,
    BLECharacteristic::PROPERTY_WRITE
  );
  pCmdChar->setCallbacks(new CommandCallbacks());
  pNexusService->start();

  // Advertise only SERVICE_NEXUS_UUID so 31-byte BLE adv packet never overflows
  // Preferred connection interval: 7.5 ms (0x06) to 22.5 ms (0x12)
  BLEAdvertising* pAdvertising = BLEDevice::getAdvertising();
  pAdvertising->addServiceUUID(SERVICE_NEXUS_UUID);
  pAdvertising->setScanResponse(true);
  pAdvertising->setMinPreferred(0x06);
  pAdvertising->setMaxPreferred(0x12);
  BLEDevice::startAdvertising();

  Serial.println("[BLE] ENDO-TWIN ESP32-S3 GATT ready (50 Hz PPG DSP / 25 Hz BLE / fast DS18B20).");
}

void loop() {
  static uint32_t last_ble_notify_ms = 0;
  static uint32_t last_env_ms = 0;
  static uint32_t last_slow_notify_ms = 0;
  static uint32_t last_retry_ms = 0;
  static uint32_t last_autogain_ms = 0;
  static uint32_t last_diag_ms = 0;
  static uint32_t last_fifo_sample_ms = 0;
  uint32_t now = millis();

  // 1. Drain EVERY fresh MAX30102 FIFO sample (exact 50 Hz, full 32-sample FIFO) -> ZERO dropped beats!
  if (ppgOK) {
    uint8_t got = drainMax30102Fifo(now);
    if (got > 0) {
      last_fifo_sample_ms = now;
    } else if (last_fifo_sample_ms > 0 && (now - last_fifo_sample_ms) >= PPG_STALL_RESET_MS) {
      Serial.println("[BLE] MAX30102 FIFO stalled >1.5s — re-initializing...");
      irValue = 0;
      redValue = 0;
      ppgDetector.resetAll();
      setupMAX30102();
      last_fifo_sample_ms = now;
    }

    // Gentle hysteresis automatic IR LED gain control every 1.5 s (never disrupts active beats)
    if (now - last_autogain_ms >= LED_AUTOGAIN_MS) {
      last_autogain_ms = now;
      if (ppgDetector.fingerPresent) {
        uint8_t nextLed = irLedLevel;
        if (irValue > 235000UL && irLedLevel > 0x18) {
          nextLed = (uint8_t)(irLedLevel - 0x06);
        } else if (irValue < 22000UL && irLedLevel < 0x90) {
          nextLed = (uint8_t)(irLedLevel + 0x06);
        }
        if (nextLed != irLedLevel) {
          irLedLevel = nextLed;
          max30102.setPulseAmplitudeIR(irLedLevel);
          max30102.setPulseAmplitudeRed(irLedLevel);
          ppgDetector.notifyLedStepChange();
        }
      } else if (irLedLevel != 0x3F) {
        irLedLevel = 0x3F;
        max30102.setPulseAmplitudeIR(irLedLevel);
        max30102.setPulseAmplitudeRed(irLedLevel);
      }
    }
  }

  // 2. Retry missing sensors (MAX30102 or DS18B20) every 4 seconds
  if (now - last_retry_ms >= SENSOR_RETRY_MS) {
    last_retry_ms = now;
    if (!ppgOK) {
      setupMAX30102();
      if (ppgOK) last_fifo_sample_ms = now;
    }
    if (!tempOK) setupTemperature();
  }

  // 3. Environmental Telemetry (BME280/BMP280 & BH1750) polled every 1000 ms
  if (now - last_env_ms >= ENV_PERIOD_MS) {
    last_env_ms = now;
    if (bmeOK) {
      float t = bme.readTemperature();
      float h = bme.readHumidity();
      float p = bme.readPressure() / 100.0F;
      if (isfinite(t) && t > -20.0f && t < 70.0f) current_room_temp = t;
      if (isfinite(h) && h >= 0.0f && h <= 100.0f) current_humidity = h;
      if (isfinite(p) && p > 300.0f && p < 1200.0f) current_pressure = p;
    } else if (bmpOK) {
      float t = bmp.readTemperature();
      float p = bmp.readPressure() / 100.0F;
      if (isfinite(t) && t > -20.0f && t < 70.0f) current_room_temp = t;
      if (isfinite(p) && p > 300.0f && p < 1200.0f) current_pressure = p;
    }
    if (lightOK) {
      float l = lightMeter.readLightLevel();
      if (isfinite(l) && l >= 0.0f) current_lux = l;
    }
  }

  // 4. Stream Fast 29-byte NexusPacket over BLE at 25 Hz (every 40 ms -> zero queue lag!)
  if (now - last_ble_notify_ms >= BLE_NOTIFY_PERIOD_MS) {
    last_ble_notify_ms = now;

    uint16_t gsr = analogRead(GSR_PIN);

    sensors_event_t a, g, temp;
    if (mpuOK) {
      mpu.getEvent(&a, &g, &temp);
    } else {
      a.acceleration.x = 0.0f;
      a.acceleration.y = 0.0f;
      a.acceleration.z = 9.81f;
    }

    bool finger = ppgDetector.fingerPresent;
    uint16_t ppgOut = 0;
    if (finger) {
      // 4x full-resolution upright bandpassed AC pulse centered at 32768:
      // eliminates 2-bit truncation, DC baseline jumps, and LED-step discontinuities.
      int32_t acScaled = (int32_t)lroundf(ppgDetector.bandpassSig * 4.0f);
      if (acScaled < -30000L) acScaled = -30000L;
      if (acScaled >  30000L) acScaled =  30000L;
      ppgOut = (uint16_t)(32768L + acScaled);
    }

    NexusPacket pkt;
    pkt.timestamp_ms = now;
    pkt.ppg_raw = ppgOut;
    pkt.gsr_raw = gsr;
    pkt.skin_temp_centi = isnan(current_skin_temp) ? -9999 : (int16_t)lroundf(current_skin_temp * 100.0f);
    pkt.room_temp_centi = isnan(current_room_temp) ? -9999 : (int16_t)lroundf(current_room_temp * 100.0f);
    pkt.humidity_centi = isnan(current_humidity) ? 0 : (uint16_t)lroundf(current_humidity * 100.0f);
    pkt.pressure_deci = isnan(current_pressure) ? 0 : (uint16_t)lroundf(current_pressure * 10.0f);
    pkt.lux_val = isnan(current_lux) ? 0 : (uint16_t)constrain((int)lroundf(current_lux), 0, 65535);
    pkt.accel_x = (int16_t)lroundf(a.acceleration.x * 100.0f);
    pkt.accel_y = (int16_t)lroundf(a.acceleration.y * 100.0f);
    pkt.accel_z = (int16_t)lroundf(a.acceleration.z * 100.0f);
    pkt.heart_rate_bpm = finger ? ppgDetector.liveHrBpm : 0;
    pkt.rr_interval_ms = finger ? ppgDetector.liveRrMs : 0;
    pkt.status_flags = (mpuOK ? FLAG_MPU_OK : 0)
                     | ((bmeOK || bmpOK) ? FLAG_ENV_OK : 0)
                     | (lightOK ? FLAG_LIGHT_OK : 0)
                     | (finger ? (FLAG_FINGER_PRESENT | FLAG_PPG_AC_CENTER) : 0)
                     | ((finger && ppgDetector.liveHrBpm > 0) ? FLAG_PPG_HR_LOCKED : 0);

    if (deviceConnected) {
      pTelemChar->setValue((uint8_t*)&pkt, sizeof(NexusPacket));
      if (!pTelemCccd || pTelemCccd->getNotifications()) {
        pTelemChar->notify();
      }

      // Notify standard SIG characteristics at 1 Hz ONLY if a client subscribed to them
      if (now - last_slow_notify_ms >= 1000) {
        last_slow_notify_ms = now;

        uint8_t hr_data[2] = {0x00, pkt.heart_rate_bpm};
        pHrChar->setValue(hr_data, 2);
        if (pHrCccd && pHrCccd->getNotifications()) {
          pHrChar->notify();
        }

        if (!isnan(current_humidity)) {
          pHumChar->setValue((uint8_t*)&pkt.humidity_centi, 2);
          if (pHumCccd && pHumCccd->getNotifications()) {
            pHumChar->notify();
          }
        }
        if (!isnan(current_pressure)) {
          uint32_t press_pa_deci = (uint32_t)lroundf(current_pressure * 1000.0f);
          pPressChar->setValue((uint8_t*)&press_pa_deci, 4);
          if (pPressCccd && pPressCccd->getNotifications()) {
            pPressChar->notify();
          }
        }
      }
    }

    // 5. Service DS18B20 right AFTER BLE notify (in the 40 ms radio quiet gap!)
    // Yields ~2.5 temperature updates/second with minimal BLE/1-Wire collision
    serviceTemperature();
  }

  // Serial diagnostics every 2 seconds for bench verification
  if (now - last_diag_ms >= 2000) {
    last_diag_ms = now;
    Serial.print("[BLE DIAG] conn=");
    Serial.print(deviceConnected ? 1 : 0);
    Serial.print(" IR=");
    Serial.print(irValue);
    Serial.print(" ACp2p=");
    Serial.print(ppgDetector.liveP2p, 1);
    Serial.print(" conf=");
    Serial.print(ppgDetector.liveConf, 2);
    Serial.print(" LED=0x");
    Serial.print(irLedLevel, HEX);
    Serial.print(" finger=");
    Serial.print(ppgDetector.fingerPresent ? 1 : 0);
    Serial.print(" HR=");
    Serial.print(ppgDetector.liveHrBpm);
    Serial.print(" RR=");
    Serial.print(ppgDetector.liveRrMs);
    Serial.print("ms skinT=");
    if (isnan(current_skin_temp)) Serial.println("NaN");
    else Serial.println(current_skin_temp, 2);
  }

  // Handle Disconnection / Advertising restart
  if (!deviceConnected && oldDeviceConnected) {
    delay(250);
    pServer->startAdvertising();
    oldDeviceConnected = deviceConnected;
    Serial.println("[BLE] Client disconnected — advertising restarted.");
  }
  if (deviceConnected && !oldDeviceConnected) {
    oldDeviceConnected = deviceConnected;
    Serial.println("[BLE] Client connected.");
  }

  delay(2);
}
