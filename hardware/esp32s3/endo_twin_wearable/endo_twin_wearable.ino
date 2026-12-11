/* ENDO-TWIN NEXUS V9.0 — Adafruit Feather ESP32-S3 2MB PSRAM
   Primary wearable firmware with MAX30102 digital optical PPG & BMP280/BME280 environmental monitoring.
   BOARD I2C BUS MAP:
     I2C SDA = GPIO8
     I2C SCL = GPIO9
     I2C Sensors:
       - MAX30102 Pulse Oximeter & PPG: 0x57
       - MPU6050 6-DoF IMU: 0x68 / 0x69
       - BMP280 / BME280 Environment: 0x76 / 0x77
       - BH1750 Ambient Light: 0x23 / 0x5C
   OTHER PERIPHERALS:
     DS18B20 Skin Temp DATA = GPIO6 (OneWire bus + 4.7k pull-up to 3.3V)
     GSR AO = GPIO5 (optional physical electrodes)
     Status LED = LED_BUILTIN (board LED)
   Commands:
     BMP, BME, BME_CHECK, SENSORS, DIAG, PING, WHOAMI, CALIBRATE,
     MAX30102, PPG_PERSON=<ID>, PPG_NEW_PERSON, PPG_CAL, PPG_PROFILE.
   CP3: $CP3,ms,ir,red,gsr,ax,ay,az,gx,gy,gz,skinT,roomT,hum,press,lux,status,crc
*/
#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <Preferences.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <BH1750.h>
#include <Adafruit_BMP280.h>
#include <Adafruit_BME280.h>
#include "MAX30105.h"
#include <math.h>

static constexpr uint8_t I2C_SDA_PIN=8, I2C_SCL_PIN=9;
static constexpr uint8_t GSR_PIN=5, ONE_WIRE_BUS=6;
// Uncomment below to read from physical GSR electrodes on GPIO5.
// By default, ENDO-TWIN NEXUS derives autonomic sympathetic tone via software from optical PPG vasoconstriction:
// #define USE_PHYSICAL_GSR
static constexpr uint8_t STATUS_LED_PIN=LED_BUILTIN;
static constexpr uint32_t BAUD_RATE=115200, TCP_PORT=7777;
static constexpr uint32_t PPG_PERIOD_MS=10, IMU_PERIOD_MS=20, GSR_PERIOD_MS=50;
static constexpr uint32_t ENV_PERIOD_MS=500, TEMP_PERIOD_MS=1000, TEMP_CONVERSION_MS=200, PACKET_PERIOD_MS=25;
static constexpr uint32_t LED_AUTOGAIN_MS=1500, PPG_STALL_RESET_MS=1500;

static const char* AP_NAME="ENDO-TWIN-S3";
static const char* AP_PASSWORD="endotwins3";

enum StatusBit : uint16_t {
  ST_PPG_LOW=0, ST_PPG_SAT=1, ST_MPU_ERR=2, ST_TEMP_ERR=3,
  ST_GSR_SAT=4, ST_I2C_ERR=5, ST_LOW_QUALITY=6, ST_BME_ERR=8,
  ST_LIGHT_ERR=9
};

MAX30105 max30102;
Adafruit_MPU6050 mpu;
BH1750 lightMeter;
Adafruit_BMP280 bmp(&Wire);
Adafruit_BME280 bme;
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature tempSensor(&oneWire);
WiFiServer server(TCP_PORT);
WiFiClient tcpClient;
Preferences prefs;

bool ppgOK=false, mpuOK=false, envOK=false, bmpOK=false, bmeOK=false, lightOK=false, tempOK=false, tempValid=false;
bool isBMP280=false;
uint8_t envChipId=0x00, envAddress=0x76;
bool tempPending=false;
uint16_t statusBase=0;
uint32_t irValue=0, redValue=0;
uint8_t irLedLevel=0x3F;
uint16_t ppgRaw=2048, gsrRaw=1200;
float ax_g=0, ay_g=0, az_g=1, gx_dps=0, gy_dps=0, gz_dps=0;
float axBias=0, ayBias=0, azBiasError=0, gxBias=0, gyBias=0, gzBias=0;
float skinTemp=NAN, roomTemp=NAN, humidity=NAN, pressure=NAN, luxValue=NAN;
uint32_t lastPPG=0, lastIMU=0, lastGSR=0, lastEnv=0, lastTempRequest=0, lastTempRead=0, lastPacket=0, lastStatus=0, lastSensorRetry=0;
uint32_t lastPpgSampleMs=0, lastLedAutogainMs=0;
uint32_t tempRequestStarted=0;
bool i2cInitAttempted=false;

String commandBuffer;
String ppgProfileId="default";
float ppgBaseline=0, ppgNoise=0, ppgP2P=0;
bool ppgCalibrated=false;

static uint8_t xorCRC(const char* s){uint8_t c=0;while(*s)c^=(uint8_t)*s++;return c;}
static void setLed(bool on){pinMode(STATUS_LED_PIN,OUTPUT);digitalWrite(STATUS_LED_PIN,on?HIGH:LOW);}

static bool probeI2C(uint8_t address){
  Wire.beginTransmission(address);
  return Wire.endTransmission()==0;
}

static uint8_t readI2CReg(uint8_t addr, uint8_t reg) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission() != 0) return 0xFF;
  Wire.requestFrom((uint8_t)addr, (uint8_t)1);
  if (Wire.available()) return Wire.read();
  return 0xFF;
}

static void scanKnownI2C(){
  Serial.println("[I2C] Scanning known devices:");
  const uint8_t addresses[]={0x23,0x5C,0x57,0x68,0x69,0x76,0x77,0x36,0x0B};
  const char* names[]={"BH1750","BH1750","MAX30102","MPU6050","MPU6050","BMP280/BME280","BMP280/BME280","MAX17048","LC709203"};
  for(size_t i=0;i<sizeof(addresses);++i){
    if(probeI2C(addresses[i])){
      Serial.print("  [I2C] FOUND ");Serial.print(names[i]);Serial.print(" at 0x");
      if(addresses[i]<16)Serial.print('0');
      Serial.println(addresses[i],HEX);
    }
  }
}

#ifdef USE_PHYSICAL_GSR
static uint16_t readADCMedian(uint8_t pin){
  uint16_t v[5];
  for(int i=0;i<5;i++){v[i]=(uint16_t)analogRead(pin);delayMicroseconds(80);}
  for(int i=1;i<5;i++){uint16_t k=v[i];int j=i-1;while(j>=0&&v[j]>k){v[j+1]=v[j];--j;}v[j+1]=k;}
  return v[2];
}
#endif

static int profileSlot(const String& id,bool allocate){
  for(int s=0;s<4;s++){String k="id"+String(s);if(prefs.getString(k.c_str(),"")==id)return s;}
  if(!allocate)return -1;
  for(int s=0;s<4;s++){String k="id"+String(s);if(prefs.getString(k.c_str(),"").length()==0)return s;}
  return -1;
}

static bool loadPPGProfile(const String& id){
  if(!prefs.begin("endo_ppg",true))return false;
  int s=profileSlot(id,false);bool ok=false;
  if(s>=0){ok=prefs.getBool((String("ok")+s).c_str(),false);
    if(ok){ppgBaseline=prefs.getFloat((String("b")+s).c_str(),0);
      ppgNoise=prefs.getFloat((String("n")+s).c_str(),1);
      ppgP2P=prefs.getFloat((String("p")+s).c_str(),0);
      ppgCalibrated=ppgBaseline>0;
    }}
  prefs.end();return ok&&ppgCalibrated;
}

static void savePPGProfile(const String& id){
  if(!ppgCalibrated)return;
  if(!prefs.begin("endo_ppg",false))return;
  int s=profileSlot(id,true);
  if(s<0){prefs.end();Serial.println("[PPG] ERROR: profile slots full");return;}
  prefs.putString((String("id")+s).c_str(),id);
  prefs.putBool((String("ok")+s).c_str(),true);
  prefs.putFloat((String("b")+s).c_str(),ppgBaseline);
  prefs.putFloat((String("n")+s).c_str(),ppgNoise);
  prefs.putFloat((String("p")+s).c_str(),ppgP2P);
  prefs.end();
}

static void calibratePPG(const String& id){
  Serial.println("[PPG] PERSONAL CALIBRATION — place finger gently on MAX30102 and stay still for 5 s");
  uint32_t start=millis(),count=0;double sum=0,sumSq=0;float mn=262143.0f,mx=0;
  while(millis()-start<5000){
    if(ppgOK){
      if(max30102.safeCheck(25)){
        uint32_t raw = max30102.getFIFOIR();
        uint32_t r = max30102.getFIFORed();
        if(raw > 5000){
          irValue = raw; redValue = r;
          sum += raw; sumSq += (double)raw * raw;
          if(raw < mn) mn = raw; if(raw > mx) mx = raw;
          count++;
        }
      }
    }
    delay(10);
  }
  if(!count){Serial.println("[PPG] FAILED: no valid optical samples; place finger over MAX30102 sensor.");return;}
  ppgBaseline=(float)(sum/count);
  float var=fmaxf(0.0f,(float)((sumSq/count)-(ppgBaseline*ppgBaseline)));
  ppgNoise=sqrtf(var);ppgP2P=mx-mn;ppgCalibrated=ppgBaseline>0;ppgProfileId=id;savePPGProfile(id);
  float q=fminf(100.0f,(ppgP2P/fmaxf(1.0f,ppgNoise))*20.0f);
  Serial.print("[PPG] profile=");Serial.println(id);
  Serial.print("[PPG] baseline=");Serial.println(ppgBaseline,2);
  Serial.print("[PPG] noise=");Serial.println(ppgNoise,2);
  Serial.print("[PPG] p2p=");Serial.println(ppgP2P,2);
  Serial.print("[PPG] quality=");Serial.println(q,1);
  if(ppgP2P<50)Serial.println("[PPG] WARNING: small waveform amplitude; adjust finger contact pressure.");
  char pcal[180];
  snprintf(pcal,sizeof(pcal),"$PCAL,%s,%.3f,%.3f,%.3f,%.1f,%lu",
           id.c_str(),ppgBaseline,ppgNoise,ppgP2P,q,(unsigned long)millis());
  Serial.println(pcal);
  if(tcpClient&&tcpClient.connected())tcpClient.println(pcal);
}

static void setupMAX30102(){
  Serial.println("\n----------------------------------------------");
  Serial.println("[MAX30102] Initializing Optical PPG Sensor...");
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  Wire.setClock(100000L);

  bool ack = probeI2C(0x57);
  Serial.print("  I2C Address 0x57: ");
  Serial.println(ack ? "ACK [FOUND]" : "NACK [NOT DETECTED]");

  if(!ack){
    Serial.println("  ❌ MAX30102 not responding at 0x57!");
    Serial.println("  Check: VIN -> 3.3V, GND -> GND, SDA -> GPIO8, SCL -> GPIO9.");
    ppgOK=false;
    statusBase|=(1u<<ST_PPG_LOW);
    Serial.println("----------------------------------------------\n");
    return;
  }

  uint8_t partID = readI2CReg(0x57, 0xFF);
  Serial.print("  Register 0xFF (Part ID): 0x");
  if(partID < 16) Serial.print("0");
  Serial.println(partID, HEX);

  // Initialize with standard 100kHz I2C speed
  if(!max30102.begin(Wire, 100000L, 0x57)){
    Serial.println("  ❌ max30102.begin() failed.");
    ppgOK=false;
    statusBase|=(1u<<ST_PPG_LOW);
    Serial.println("----------------------------------------------\n");
    return;
  }

  // Restore Wire bus pins to ensure bus stability
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  Wire.setClock(100000L);

  ppgOK=true;
  statusBase&=~(1u<<ST_PPG_LOW);

  // High-sensitivity balanced LED drive (~12.6mA), 200 Hz / 4-avg = exact 50 Hz, 16384 nA range prevents saturation
  irLedLevel = 0x3F;
  byte sampleAverage = 4;
  byte ledMode = 2; // 2 = Red + IR mode
  int sampleRate = 200;
  int pulseWidth = 411; // 18-bit ADC resolution
  int adcRange = 16384;
  max30102.setup(irLedLevel, sampleAverage, ledMode, sampleRate, pulseWidth, adcRange);
  max30102.setPulseAmplitudeRed(irLedLevel);
  max30102.setPulseAmplitudeIR(irLedLevel);
  max30102.setPulseAmplitudeGreen(0);
  max30102.clearFIFO();
  lastPpgSampleMs = millis();

  Serial.println("  ✅ MAX30102 initialized successfully!");
  Serial.println("     Mode: Red + IR, 50 Hz (200Hz/4-avg), 18-bit ADC, 16384 nA, direct 32-sample FIFO.");
  Serial.println("----------------------------------------------\n");
}

static void checkEnvSensor(){
  Serial.println("\n==============================================");
  Serial.println("  ENDO-TWIN BMP280 / BME280 HARDWARE CHECK");
  Serial.println("==============================================");
  Serial.print("  I2C Pins: SDA=GPIO"); Serial.print(I2C_SDA_PIN);
  Serial.print(", SCL=GPIO"); Serial.println(I2C_SCL_PIN);

  bool ack76 = probeI2C(0x76);
  bool ack77 = probeI2C(0x77);

  Serial.print("  Address 0x76: ");
  Serial.println(ack76 ? "ACK [FOUND]" : "NACK [NO RESPONSE]");
  Serial.print("  Address 0x77: ");
  Serial.println(ack77 ? "ACK [FOUND]" : "NACK [NO RESPONSE]");

  if(!ack76 && !ack77){
    Serial.println("  ❌ RESULT: Sensor is NOT responding on I2C bus!");
    Serial.println("  Troubleshooting Checklist:");
    Serial.println("    1. VCC / VIN: Check sensor is powered by 3.3V.");
    Serial.println("    2. GND: Check solid ground connection.");
    Serial.println("    3. SDA: Must connect to Feather ESP32-S3 GPIO8.");
    Serial.println("    4. SCL: Must connect to Feather ESP32-S3 GPIO9.");
    Serial.println("    5. SDO pin: Leave unconnected/pull to GND for 0x76, or pull to 3.3V for 0x77.");
    envOK=false; bmpOK=false; bmeOK=false;
    statusBase|=(1u<<ST_BME_ERR);
    Serial.println("==============================================\n");
    return;
  }

  uint8_t addr = ack76 ? 0x76 : 0x77;
  envAddress = addr;
  uint8_t chipId = readI2CReg(addr, 0xD0);
  envChipId = chipId;

  Serial.print("  Found sensor at 0x"); Serial.print(addr, HEX);
  Serial.print(" | Register 0xD0 (Chip ID): 0x");
  if(chipId < 16) Serial.print("0");
  Serial.println(chipId, HEX);

  // 1. Try BMP280 initialization (Chip ID 0x58, 0x56, 0x57)
  if(chipId == 0x58 || chipId == 0x56 || chipId == 0x57 || !bmeOK){
    isBMP280 = true;
    Serial.println("  ℹ️ Detected Bosch BMP280 (Temp + Pressure). Initializing...");
    bmpOK = bmp.begin(addr);
    if(bmpOK){
      envOK = true;
      statusBase &= ~(1u << ST_BME_ERR);
      bmp.setSampling(Adafruit_BMP280::MODE_NORMAL,
                      Adafruit_BMP280::SAMPLING_X2,
                      Adafruit_BMP280::SAMPLING_X16,
                      Adafruit_BMP280::FILTER_X16,
                      Adafruit_BMP280::STANDBY_MS_500);
      float t = bmp.readTemperature();
      float p = bmp.readPressure() / 100.0f;
      if(isfinite(t)) roomTemp = t;
      if(isfinite(p)) pressure = p;
      humidity = NAN; // BMP280 does not measure relative humidity
      Serial.println("  ✅ STATUS: BMP280 IS FULLY OPERATIONAL AND WORKING!");
      Serial.print("     Live Readings -> Temp: "); Serial.print(t, 2); Serial.print(" °C | Pressure: ");
      Serial.print(p, 1); Serial.println(" hPa | Humidity: N/A (BMP280)");
      Serial.println("==============================================\n");
      return;
    }
  }

  // 2. Try BME280 initialization (Chip ID 0x60)
  if(chipId == 0x60 || !bmpOK){
    bmeOK = bme.begin(addr, &Wire);
    if(bmeOK){
      isBMP280 = false;
      envOK = true;
      statusBase &= ~(1u << ST_BME_ERR);
      float t = bme.readTemperature();
      float h = bme.readHumidity();
      float p = bme.readPressure() / 100.0f;
      if(isfinite(t)) roomTemp = t;
      if(isfinite(h)) humidity = h;
      if(isfinite(p)) pressure = p;
      Serial.println("  ✅ STATUS: BME280 IS FULLY OPERATIONAL AND WORKING!");
      Serial.print("     Live Readings -> Temp: "); Serial.print(t, 2); Serial.print(" °C | Humidity: ");
      Serial.print(h, 1); Serial.print(" % | Pressure: "); Serial.print(p, 1); Serial.println(" hPa");
      Serial.println("==============================================\n");
      return;
    }
  }

  // 3. Fallback: attempt BMP280 on any address
  bmpOK = bmp.begin(addr);
  if(bmpOK){
    isBMP280 = true; envOK = true;
    statusBase &= ~(1u << ST_BME_ERR);
    roomTemp = bmp.readTemperature();
    pressure = bmp.readPressure() / 100.0f;
    humidity = NAN;
    Serial.println("  ✅ STATUS: BMP280 fallback initialization succeeded!");
  } else {
    envOK = false;
    statusBase |= (1u << ST_BME_ERR);
    Serial.println("  ❌ STATUS: Failed to initialize environmental sensor.");
  }
  Serial.println("==============================================\n");
}

static void setupMPU(){
  mpuOK=mpu.begin(0x68,&Wire);
  if(!mpuOK)mpuOK=mpu.begin(0x69,&Wire);
  if(mpuOK){
    statusBase&=~(1u<<ST_MPU_ERR);
    mpu.setAccelerometerRange(MPU6050_RANGE_4_G);
    mpu.setGyroRange(MPU6050_RANGE_500_DEG);
    mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
  }else statusBase|=(1u<<ST_MPU_ERR);
}

static void setupEnv(){
  lightOK=lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE,0x23,&Wire);
  if(!lightOK)lightOK=lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE,0x5C,&Wire);
  if(lightOK)statusBase&=~(1u<<ST_LIGHT_ERR);else statusBase|=(1u<<ST_LIGHT_ERR);

  checkEnvSensor();
}

static void setupTemperature(){
  tempSensor.begin();
  tempSensor.setResolution(10);
  tempSensor.setWaitForConversion(false);
  tempOK=false;
  tempValid=false;
  const uint8_t count=tempSensor.getDeviceCount();
  Serial.print("[TEMP] devices on GPIO6: ");Serial.println(count);
  if(count>0){
    DeviceAddress addr;
    if(tempSensor.getAddress(addr,0)){
      Serial.print("[TEMP] DS18B20 ROM=");
      for(uint8_t i=0;i<8;i++){if(addr[i]<16)Serial.print('0');Serial.print(addr[i],HEX);}
      Serial.println();
      tempOK=true;
      statusBase&=~(1u<<ST_TEMP_ERR);
      tempSensor.requestTemperatures();
      tempPending=true;
      tempRequestStarted=millis();
      lastTempRequest=millis();
    }else{
      Serial.println("[TEMP] device count >0 but ROM address could not be read");
      statusBase|=(1u<<ST_TEMP_ERR);
    }
  }else{
    statusBase|=(1u<<ST_TEMP_ERR);
    Serial.println("[TEMP] DS18B20 not found on GPIO6; check DATA + 4.7k pull-up to 3V3");
  }
}

static void calibrateIMU(){
  if(!mpuOK)return;
  const int N=80;float sx=0,sy=0,sz=0,sgx=0,sgy=0,sgz=0;
  for(int i=0;i<N;i++){
    sensors_event_t a,g,t;mpu.getEvent(&a,&g,&t);
    sx+=a.acceleration.x/9.80665f;sy+=a.acceleration.y/9.80665f;sz+=a.acceleration.z/9.80665f;
    sgx+=g.gyro.x*57.29578f;sgy+=g.gyro.y*57.29578f;sgz+=g.gyro.z*57.29578f;delay(5);
  }
  axBias=sx/N;ayBias=sy/N;float zm=sz/N;azBiasError=zm-((zm>=0)?1.0f:-1.0f);
  gxBias=sgx/N;gyBias=sgy/N;gzBias=sgz/N;
}

static bool readMaxReg8(uint8_t reg, uint8_t& out){
  Wire.beginTransmission((uint8_t)0x57);
  Wire.write(reg);
  if(Wire.endTransmission(false)!=0) return false;
  if(Wire.requestFrom((uint8_t)0x57,(uint8_t)1)!=1) return false;
  out=(uint8_t)Wire.read();
  return true;
}

static void readPPG(){
  if(!ppgOK) return;
  uint32_t now = millis();

  // 1. Direct 32-sample hardware FIFO drain (fixes safeCheck()==true bug & missing nextSample() 6.25 Hz aliasing!)
  uint8_t wrPtr = 0, rdPtr = 0;
  uint8_t gotSamples = 0;
  if(readMaxReg8(0x04, wrPtr) && readMaxReg8(0x06, rdPtr)){
    uint8_t numSamples = (uint8_t)((wrPtr - rdPtr) & 0x1F);
    uint8_t processed = 0;
    while(processed < numSamples){
      uint8_t chunk = (uint8_t)((numSamples - processed) > 4 ? 4 : (numSamples - processed));
      uint8_t bytesToRead = (uint8_t)(chunk * 6);
      Wire.beginTransmission((uint8_t)0x57);
      Wire.write((uint8_t)0x07);
      if(Wire.endTransmission(false)!=0) break;
      uint8_t got = (uint8_t)Wire.requestFrom((uint8_t)0x57, bytesToRead);
      if(got != bytesToRead){
        while(Wire.available()) Wire.read();
        break;
      }
      for(uint8_t k=0; k<chunk; ++k){
        uint32_t r0=(uint32_t)Wire.read(), r1=(uint32_t)Wire.read(), r2=(uint32_t)Wire.read();
        uint32_t i0=(uint32_t)Wire.read(), i1=(uint32_t)Wire.read(), i2=(uint32_t)Wire.read();
        uint32_t rSample = ((r0<<16)|(r1<<8)|r2) & 0x3FFFFUL;
        uint32_t iSample = ((i0<<16)|(i1<<8)|i2) & 0x3FFFFUL;
        if(iSample == 0x3FFFFUL && irValue < 220000UL){
          processed++;
          continue;
        }
        redValue = rSample;
        irValue = iSample;
        gotSamples++;
        processed++;
      }
    }
  }

  if(gotSamples > 0){
    lastPpgSampleMs = now;
  } else if(lastPpgSampleMs > 0 && (now - lastPpgSampleMs) >= PPG_STALL_RESET_MS){
    Serial.println("[MAX30102] FIFO stalled >1.5s — re-initializing...");
    irValue = 0;
    redValue = 0;
    setupMAX30102();
    lastPpgSampleMs = now;
    return;
  }

  // 2. Gentle hysteresis LED auto-gain every 1.5s to prevent saturation or weak signal
  if(now - lastLedAutogainMs >= LED_AUTOGAIN_MS){
    lastLedAutogainMs = now;
    if(irValue >= 5000UL){
      uint8_t nextLed = irLedLevel;
      if(irValue > 235000UL && irLedLevel > 0x18) nextLed = (uint8_t)(irLedLevel - 0x06);
      else if(irValue < 22000UL && irLedLevel < 0x90) nextLed = (uint8_t)(irLedLevel + 0x06);
      if(nextLed != irLedLevel){
        irLedLevel = nextLed;
        max30102.setPulseAmplitudeIR(irLedLevel);
        max30102.setPulseAmplitudeRed(irLedLevel);
      }
    } else if(irLedLevel != 0x3F){
      irLedLevel = 0x3F;
      max30102.setPulseAmplitudeIR(irLedLevel);
      max30102.setPulseAmplitudeRed(irLedLevel);
    }
  }

  // 3. Compute dynamic AC cardiac waveform proxy centered at 2048 (upright systole = positive)
  if(irValue >= 5000UL){
    static float irDC = 0.0f;
    if(irDC < 1000.0f || fabsf((float)irValue - irDC) > fmaxf(irDC * 0.08f, 3000.0f)){
      irDC = (float)irValue;
    }
    irDC = 0.985f * irDC + 0.015f * (float)irValue;
    float ac = -((float)irValue - irDC);
    ppgRaw = (uint16_t)constrain(2048.0f + (ac * 0.8f), 50.0f, 4000.0f);
  } else {
    ppgRaw = 2048;
  }

  // 4. Update status bits based on finger detection
  if(irValue < 5000UL){
    statusBase |= (1u << ST_PPG_LOW); // Finger not on sensor
  } else {
    statusBase &= ~(1u << ST_PPG_LOW); // Finger present
  }
  if(irValue > 250000UL || redValue > 250000UL){
    statusBase |= (1u << ST_PPG_SAT);
  } else {
    statusBase &= ~(1u << ST_PPG_SAT);
  }
}

static uint16_t makeStatus(){
  uint16_t st=statusBase;
  if(irValue < 5000) st|=(1u<<ST_PPG_LOW);
  if(irValue > 250000UL || redValue > 250000UL) st|=(1u<<ST_PPG_SAT);
  if(gsrRaw < 5 || gsrRaw > 4090) st|=(1u<<ST_GSR_SAT);
  if(!tempValid) st|=(1u<<ST_TEMP_ERR);
  return st;
}

static void sendPacket(){
  char ax[16],ay[16],az[16],gx[16],gy[16],gz[16],st[16],rt[16],hu[16],pr[16],lx[16];
  dtostrf(ax_g,1,4,ax);dtostrf(ay_g,1,4,ay);dtostrf(az_g,1,4,az);
  dtostrf(gx_dps,1,3,gx);dtostrf(gy_dps,1,3,gy);dtostrf(gz_dps,1,3,gz);
  if(isnan(skinTemp)) snprintf(st,sizeof(st),"nan"); else dtostrf(skinTemp,1,2,st);
  if(isnan(roomTemp)) snprintf(rt,sizeof(rt),"nan"); else dtostrf(roomTemp,1,2,rt);
  if(isnan(humidity)) snprintf(hu,sizeof(hu),"nan"); else dtostrf(humidity,1,1,hu);
  if(isnan(pressure)) snprintf(pr,sizeof(pr),"nan"); else dtostrf(pressure,1,1,pr);
  if(isnan(luxValue)) snprintf(lx,sizeof(lx),"nan"); else dtostrf(luxValue,1,1,lx);
  char payload[340];uint16_t status=makeStatus();

  // Primary ENDO-TWIN CP3 telemetry frame with digital MAX30102 (IR + Red):
  // Format: $CP3,ms,ir,red,gsr,ax,ay,az,gx,gy,gz,skinT,roomT,hum,press,lux,status
  snprintf(payload,sizeof(payload),"$CP3,%lu,%lu,%lu,%u,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%u",
    millis(),(unsigned long)irValue,(unsigned long)redValue,(unsigned)gsrRaw,
    ax,ay,az,gx,gy,gz,st,rt,hu,pr,lx,(unsigned)status);

  char line[380];uint8_t crc=xorCRC(payload);
  snprintf(line,sizeof(line),"%s,%02X\n",payload,crc);
  Serial.print(line);if(tcpClient&&tcpClient.connected())tcpClient.print(line);
}

static void sendAck(const char* s){Serial.println(s);if(tcpClient&&tcpClient.connected())tcpClient.println(s);}

static void printSensorSummary(){
  Serial.println("\n[SENSORS] HARDWARE SUMMARY:");
  Serial.print("  I2C Bus: SDA=GPIO");Serial.print(I2C_SDA_PIN);Serial.print(" SCL=GPIO");Serial.println(I2C_SCL_PIN);
  Serial.print("  MAX30102 PPG (0x57): ");Serial.print(ppgOK?"OK":"ERR");
  Serial.print(" (IR=");Serial.print(irValue);Serial.print(" RED=");Serial.print(redValue);Serial.println(")");
#ifdef USE_PHYSICAL_GSR
  Serial.print("  GSR GPIO");Serial.print(GSR_PIN);Serial.print(" raw=");Serial.println(gsrRaw);
#else
  Serial.print("  Autonomic Tone (Optical DASI/PVI Proxy): ");Serial.println(gsrRaw);
#endif
  Serial.print("  DS18B20 GPIO");Serial.print(ONE_WIRE_BUS);Serial.print(": ");Serial.print(tempOK?"OK":"ERR");
  Serial.print(" (SkinTemp=");Serial.print(skinTemp,2);Serial.println(" C)");
  Serial.print("  MPU6050 (0x68): ");Serial.println(mpuOK?"OK":"ERR");
  Serial.print("  BH1750 (0x23): ");Serial.print(lightOK?"OK":"ERR");
  Serial.print(" (Lux=");Serial.print(luxValue,1);Serial.println(")");
  Serial.print("  Environment Sensor (0x");Serial.print(envAddress,HEX);Serial.print(" ChipID=0x");
  if(envChipId<16)Serial.print("0");Serial.print(envChipId,HEX);Serial.print("): ");
  if(bmpOK) Serial.print("BMP280 OK");
  else if(bmeOK) Serial.print("BME280 OK");
  else Serial.print("ERR");
  if(bmpOK || bmeOK){
    Serial.print(" (Temp=");Serial.print(roomTemp,2);Serial.print(" C, Press=");
    Serial.print(pressure,1);Serial.print(" hPa");
    if(!isBMP280 && isfinite(humidity)){
      Serial.print(", Hum=");Serial.print(humidity,1);Serial.print(" %");
    }
    Serial.println(")");
  } else {
    Serial.println();
  }
  Serial.println();
}

static void handleCommand(String c){
  c.trim();if(!c.length())return;
  if(c=="PING")sendAck("$ACK,PONG,00");
  else if(c=="WHOAMI")sendAck("$ACK,WHOAMI,ENDO-TWIN-FEATHER-S3-MAX30102-BMP280");
  else if(c=="SENSORS"||c=="DIAG"){scanKnownI2C();checkEnvSensor();setupMAX30102();printSensorSummary();}
  else if(c=="BMP"||c=="BME"||c=="BME_CHECK"||c=="BME280"||c=="BMP280"){checkEnvSensor();}
  else if(c=="MAX30102"||c=="PPG"||c=="PPG_CHECK"){setupMAX30102();}
  else if(c=="CALIBRATE"){calibrateIMU();sendAck("$ACK,CALIBRATE,IMU-RESET");}
  else if(c=="PPG_PROFILE"){Serial.print("[PPG] Active profile: ");Serial.println(ppgProfileId);Serial.print("[PPG] Calibrated: ");Serial.println(ppgCalibrated?"YES":"NO");}
  else if(c=="PPG_CAL"||c=="PPG_NEW_PERSON")calibratePPG(ppgProfileId);
  else if(c.startsWith("PPG_PERSON=")){
    String id=c.substring(11);id.trim();if(id.length()>24)id=id.substring(0,24);
    if(id.length()){ppgProfileId=id;ppgCalibrated=loadPPGProfile(id);Serial.print("[PPG] Active profile: ");Serial.println(id);Serial.println(ppgCalibrated?"[PPG] Saved calibration loaded":"[PPG] No saved calibration; send PPG_NEW_PERSON");}
  }else if(c=="LED,G")setLed(true);
  else if(c=="LED,Y"||c=="LED,R")setLed(false);
}

static void readCommands(Stream& s){
  while(s.available()){
    char c=(char)s.read();
    if(c=='\n'||c=='\r'){
      if(commandBuffer.length()){handleCommand(commandBuffer);commandBuffer="";}
    }else if(commandBuffer.length()<80) commandBuffer+=c;
  }
}

static void setupWiFi(){WiFi.mode(WIFI_AP);WiFi.softAP(AP_NAME,AP_PASSWORD);delay(100);Serial.print("[WIFI] AP IP=");Serial.println(WiFi.softAPIP());server.begin();server.setNoDelay(true);}

void setup(){
  Serial.begin(BAUD_RATE);delay(1200);setLed(false);
  Serial.println("\n==============================================");
  Serial.println("ENDO-TWIN NEXUS V9.0 — WEARABLE CONTROLLER");
  Serial.println("ADAFRUIT FEATHER ESP32-S3 (MAX30102 + BMP280)");
  Serial.println("USB SERIAL 115200 • CP3 DUAL-OPTICAL TELEMETRY");
  Serial.println("==============================================");

#if defined(PIN_I2C_POWER)
  pinMode(PIN_I2C_POWER,OUTPUT);
  digitalWrite(PIN_I2C_POWER,HIGH);
  delay(25);
  Serial.print("[I2C] POWER PIN GPIO");Serial.print(PIN_I2C_POWER);Serial.println(" HIGH");
#endif

  Wire.begin(I2C_SDA_PIN,I2C_SCL_PIN);
  Wire.setClock(100000L); // 100 kHz standard I2C for high reliability across all sensors
  Wire.setTimeOut(25);
  Serial.print("[I2C] Bus initialized: SDA=GPIO");Serial.print(I2C_SDA_PIN);Serial.print(", SCL=GPIO");Serial.println(I2C_SCL_PIN);

#ifdef USE_PHYSICAL_GSR
  analogReadResolution(12);
  analogSetPinAttenuation(GSR_PIN,ADC_11db);
  pinMode(GSR_PIN,INPUT);
#endif

  if(!prefs.begin("endo_ppg",true)){Serial.println("[PPG] Preferences unavailable");}
  else{prefs.end();loadPPGProfile(ppgProfileId);}

  tempSensor.begin();
  setupWiFi();
  setLed(true);
  Serial.println("[READY] Streaming $CP3 every 50 ms");
}

void loop(){
  uint32_t now=millis();

  if(!i2cInitAttempted && now>=1200){
    i2cInitAttempted=true;
    Serial.println("[SENSORS] Initializing hardware sensors on I2C & 1-Wire...");
    scanKnownI2C();
    setupMAX30102();
    setupMPU();
    setupEnv();
    setupTemperature();
    calibrateIMU();
    printSensorSummary();
  }
  if(i2cInitAttempted && now-lastSensorRetry>=5000){
    lastSensorRetry=now;
    if(!ppgOK) setupMAX30102();
    if(!mpuOK) setupMPU();
    if(!envOK || !lightOK) setupEnv();
    if(!tempOK) setupTemperature();
  }

  WiFiClient in=server.available();
  if(in){
    if(tcpClient&&tcpClient.connected())tcpClient.stop();
    tcpClient=in;tcpClient.setNoDelay(true);
    tcpClient.println("$ACK,CONNECTED,ENDO-TWIN-FEATHER-S3-MAX30102-BMP280");
  }

  if(now-lastPPG>=PPG_PERIOD_MS){
    lastPPG=now;
    readPPG();
  }

  if(now-lastGSR>=GSR_PERIOD_MS){
    lastGSR=now;
#ifdef USE_PHYSICAL_GSR
    gsrRaw=readADCMedian(GSR_PIN);
#else
    // Optical autonomic sympathetic tone proxy from MAX30102 plethysmogram:
    if(ppgOK && irValue >= 5000){
      static uint32_t irRunningBaseline = 100000;
      irRunningBaseline = (uint32_t)(0.96f * irRunningBaseline + 0.04f * irValue);
      int32_t acSwing = abs((int32_t)irValue - (int32_t)irRunningBaseline);
      gsrRaw = (uint16_t)constrain(1200 + (acSwing / 12), 200, 3800);
    } else {
      gsrRaw = 1200;
    }
#endif
  }

  if(now-lastIMU>=IMU_PERIOD_MS){
    lastIMU=now;
    if(mpuOK){
      sensors_event_t a,g,t;mpu.getEvent(&a,&g,&t);
      ax_g=a.acceleration.x/9.80665f-axBias;ay_g=a.acceleration.y/9.80665f-ayBias;
      az_g=a.acceleration.z/9.80665f-azBiasError;
      gx_dps=g.gyro.x*57.29578f-gxBias;gy_dps=g.gyro.y*57.29578f-gyBias;gz_dps=g.gyro.z*57.29578f-gzBias;
    }
  }

  if(now-lastEnv>=ENV_PERIOD_MS){
    lastEnv=now;
    if(lightOK){float v=lightMeter.readLightLevel();if(isfinite(v))luxValue=v;}
    if(bmpOK){
      float t=bmp.readTemperature(), p=bmp.readPressure()/100.0f;
      if(isfinite(t)&&t>-40.0f&&t<85.0f) roomTemp=t;
      if(isfinite(p)&&p>300.0f&&p<1200.0f) pressure=p;
      humidity=NAN;
    } else if(bmeOK){
      float t=bme.readTemperature(), h=bme.readHumidity(), p=bme.readPressure()/100.0f;
      if(isfinite(t)) roomTemp=t;
      if(isfinite(h)) humidity=h;
      if(isfinite(p)) pressure=p;
    }
  }

  if(!tempOK && now-lastTempRequest>=5000){
    lastTempRequest=now;
    setupTemperature();
  }
  if(!tempPending && tempOK && now-lastTempRequest>=TEMP_PERIOD_MS){
    tempSensor.requestTemperatures();
    tempPending=true;
    tempRequestStarted=now;
    lastTempRequest=now;
  }
  if(tempPending && now-tempRequestStarted>=TEMP_CONVERSION_MS){
    const float t=tempSensor.getTempCByIndex(0);
    tempPending=false;
    if(t!=DEVICE_DISCONNECTED_C && isfinite(t) && t>-55.0f && t<125.0f){
      skinTemp=t;
      tempValid=true;
      tempOK=true;
      statusBase&=~(1u<<ST_TEMP_ERR);
    }else{
      tempValid=false;
      tempOK=false;
      statusBase|=(1u<<ST_TEMP_ERR);
    }
  }

  if(now-lastPacket>=PACKET_PERIOD_MS){lastPacket=now;sendPacket();}

  if(now-lastStatus>=2000){
    lastStatus=now;
    Serial.print("[STATUS] MAX30102_IR=");Serial.print(irValue);
    Serial.print(" RED=");Serial.print(redValue);
    Serial.print(" PPG_AC=");Serial.print(ppgRaw);
    Serial.print(" GSR=");Serial.print(gsrRaw);
    Serial.print(" MPU=");Serial.print(mpuOK?"OK":"ERR");
    Serial.print(" DS18B20=");Serial.print(tempValid?"OK":"ERR");
    Serial.print(" ENV=");Serial.print(envOK?(isBMP280?"BMP280":"BME280"):"ERR");
    Serial.print(" BH1750=");Serial.print(lightOK?"OK":"ERR");
    Serial.print(" skinT=");Serial.print(skinTemp,2);
    Serial.print(" roomT=");Serial.print(roomTemp,2);
    Serial.print(" press=");Serial.print(pressure,1);
    Serial.print(" STATUS=");Serial.println(makeStatus());
  }

  readCommands(Serial);
  if(tcpClient&&tcpClient.connected())readCommands(tcpClient);
  else if(tcpClient)tcpClient.stop();
  delay(1);
}