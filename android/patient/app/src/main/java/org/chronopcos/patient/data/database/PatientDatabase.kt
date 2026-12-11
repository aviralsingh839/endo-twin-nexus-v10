package org.chronopcos.patient.data.database

import android.content.Context
import androidx.room.*
import androidx.sqlite.db.SupportSQLiteDatabase

/**
 * ENDO-TWIN Patient Database - Local-first SQLite via Room (v4)
 * All patient-specific records contain patientId for strict single-patient isolation.
 */

@Entity(tableName = "patients")
data class PatientEntity(
    @PrimaryKey val patientId: String,
    val anonymousId: String,
    val displayName: String? = null,
    val ageYears: Double? = null,
    val bmi: Double? = null,
    val isDemo: Boolean = false,
    val createdAt: Long,
    val updatedAt: Long
)

@Entity(
    tableName = "measurements",
    foreignKeys = [ForeignKey(entity = PatientEntity::class, parentColumns = ["patientId"], childColumns = ["patientId"], onDelete = ForeignKey.CASCADE)],
    indices = [Index("patientId")]
)
data class MeasurementEntity(
    @PrimaryKey val measurementId: String,
    val patientId: String,
    val type: String,
    val value: Double,
    val unit: String,
    val timestamp: Long,
    val quality: Double,
    val provenance: String,
    val source: String,
    val isDemo: Boolean = false,
    val createdAt: Long
)

@Entity(
    tableName = "timeline",
    foreignKeys = [ForeignKey(entity = PatientEntity::class, parentColumns = ["patientId"], childColumns = ["patientId"], onDelete = ForeignKey.CASCADE)],
    indices = [Index("patientId")]
)
data class TimelineEntity(
    @PrimaryKey val timelineId: String,
    val patientId: String,
    val eventType: String,
    val eventDate: Long,
    val title: String,
    val description: String,
    val provenance: String,
    val isDemo: Boolean = false,
    val createdAt: Long
)

@Entity(tableName = "public_studies")
data class PublicStudyEntity(
    @PrimaryKey val studyId: String,
    val participantId: String,
    val startedAt: Long,
    val plannedEndAt: Long,
    val endedAt: Long? = null,
    val consentAcknowledged: Boolean = false,
    val status: String = "ACTIVE"
)

@Entity(tableName = "raw_sensor_packets")
data class RawSensorPacketEntity(
    @PrimaryKey val packetId: String,
    val patientId: String,
    val transport: String,
    val payload: String,
    val receivedAt: Long,
    val crcValid: Boolean,
    val isDemo: Boolean = false
)

@Entity(
    tableName = "reports",
    foreignKeys = [ForeignKey(entity = PatientEntity::class, parentColumns = ["patientId"], childColumns = ["patientId"], onDelete = ForeignKey.CASCADE)],
    indices = [Index("patientId")]
)
data class ReportEntity(
    @PrimaryKey val reportId: String,
    val patientId: String,
    val reportType: String,
    val contentText: String,
    val createdAt: Long,
    val isDemo: Boolean = false
)

@Entity(tableName = "symptom_logs", indices = [Index("patientId")])
data class SymptomLogEntity(
    @PrimaryKey val logId: String,
    val patientId: String,
    val symptomType: String,
    val severity: Int,
    val cycleDay: Int? = null,
    val notes: String = "",
    val loggedAt: Long
)

@Entity(tableName = "cycle_entries", indices = [Index("patientId")])
data class CycleEntryEntity(
    @PrimaryKey val entryId: String,
    val patientId: String,
    val eventType: String, // period_start, period_end, ovulation, spotting, bbt_log
    val cycleDay: Int,
    val cycleLengthDays: Int = 28,
    val bbtCelsius: Double? = null,
    val notes: String = "",
    val recordedAt: Long
)

@Entity(tableName = "branch_assessments", indices = [Index("patientId")])
data class BranchAssessmentEntity(
    @PrimaryKey val assessmentId: String,
    val patientId: String,
    val branchId: String, // pcos, endometriosis, thyroid, diabetes, pots
    val riskScore: Double, // 0.0 - 1.0 research screening index
    val uncertaintyBand: String,
    val topDrivers: String,
    val inputSummary: String,
    val createdAt: Long
)

@Dao
interface PatientDao {
    @Query("SELECT * FROM patients WHERE patientId = :patientId LIMIT 1")
    suspend fun getPatient(patientId: String): PatientEntity?

    @Query("SELECT * FROM patients LIMIT 1")
    suspend fun getCurrentPatient(): PatientEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertPatient(patient: PatientEntity)

    @Query("SELECT * FROM measurements WHERE patientId = :patientId ORDER BY timestamp DESC")
    suspend fun getMeasurements(patientId: String): List<MeasurementEntity>

    @Query("SELECT * FROM timeline WHERE patientId = :patientId ORDER BY eventDate DESC")
    suspend fun getTimeline(patientId: String): List<TimelineEntity>

    @Query("SELECT * FROM reports WHERE patientId = :patientId ORDER BY createdAt DESC")
    suspend fun getReports(patientId: String): List<ReportEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertMeasurement(measurement: MeasurementEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertTimelineEvent(event: TimelineEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertReport(report: ReportEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertRawPacket(packet: RawSensorPacketEntity)

    @Query("SELECT * FROM raw_sensor_packets WHERE patientId = :patientId ORDER BY receivedAt DESC")
    suspend fun getRawPackets(patientId: String): List<RawSensorPacketEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertPublicStudy(study: PublicStudyEntity)

    @Query("SELECT * FROM public_studies ORDER BY startedAt DESC LIMIT 1")
    suspend fun getLatestPublicStudy(): PublicStudyEntity?

    @Query("UPDATE public_studies SET endedAt=:endedAt, status=:status WHERE studyId=:studyId")
    suspend fun finishPublicStudy(studyId: String, endedAt: Long, status: String)

    @Query("SELECT COUNT(*) FROM raw_sensor_packets WHERE patientId=:patientId AND receivedAt BETWEEN :from AND :to")
    suspend fun countRawPackets(patientId: String, from: Long, to: Long): Int

    @Query("SELECT COUNT(*) FROM raw_sensor_packets WHERE patientId=:patientId AND receivedAt BETWEEN :from AND :to AND crcValid=1")
    suspend fun countValidPackets(patientId: String, from: Long, to: Long): Int

    @Query("SELECT MIN(receivedAt) FROM raw_sensor_packets WHERE patientId=:patientId AND receivedAt BETWEEN :from AND :to")
    suspend fun firstPacketAt(patientId: String, from: Long, to: Long): Long?

    @Query("SELECT MAX(receivedAt) FROM raw_sensor_packets WHERE patientId=:patientId AND receivedAt BETWEEN :from AND :to")
    suspend fun lastPacketAt(patientId: String, from: Long, to: Long): Long?

    // V10.0 local-first Symptom, Cycle & 5-Branch Assessment tables
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertSymptomLog(log: SymptomLogEntity)

    @Query("SELECT * FROM symptom_logs WHERE patientId = :patientId ORDER BY loggedAt DESC LIMIT 100")
    suspend fun getSymptomLogs(patientId: String): List<SymptomLogEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertCycleEntry(entry: CycleEntryEntity)

    @Query("SELECT * FROM cycle_entries WHERE patientId = :patientId ORDER BY recordedAt DESC LIMIT 100")
    suspend fun getCycleEntries(patientId: String): List<CycleEntryEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertBranchAssessment(assessment: BranchAssessmentEntity)

    @Query("SELECT * FROM branch_assessments WHERE patientId = :patientId ORDER BY createdAt DESC LIMIT 50")
    suspend fun getBranchAssessments(patientId: String): List<BranchAssessmentEntity>

    @Query("SELECT * FROM branch_assessments WHERE patientId = :patientId AND branchId = :branchId ORDER BY createdAt DESC LIMIT 1")
    suspend fun getLatestAssessmentForBranch(patientId: String, branchId: String): BranchAssessmentEntity?
}

val MIGRATION_2_3 = object : androidx.room.migration.Migration(2, 3) {
    override fun migrate(db: SupportSQLiteDatabase) {
        db.execSQL("CREATE TABLE IF NOT EXISTS public_studies (studyId TEXT NOT NULL, participantId TEXT NOT NULL, startedAt INTEGER NOT NULL, plannedEndAt INTEGER NOT NULL, endedAt INTEGER, consentAcknowledged INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'ACTIVE', PRIMARY KEY(studyId))")
    }
}

val MIGRATION_3_4 = object : androidx.room.migration.Migration(3, 4) {
    override fun migrate(db: SupportSQLiteDatabase) {
        db.execSQL("CREATE TABLE IF NOT EXISTS symptom_logs (logId TEXT NOT NULL, patientId TEXT NOT NULL, symptomType TEXT NOT NULL, severity INTEGER NOT NULL, cycleDay INTEGER, notes TEXT NOT NULL, loggedAt INTEGER NOT NULL, PRIMARY KEY(logId))")
        db.execSQL("CREATE INDEX IF NOT EXISTS index_symptom_logs_patientId ON symptom_logs(patientId)")
        db.execSQL("CREATE TABLE IF NOT EXISTS cycle_entries (entryId TEXT NOT NULL, patientId TEXT NOT NULL, eventType TEXT NOT NULL, cycleDay INTEGER NOT NULL, cycleLengthDays INTEGER NOT NULL, bbtCelsius REAL, notes TEXT NOT NULL, recordedAt INTEGER NOT NULL, PRIMARY KEY(entryId))")
        db.execSQL("CREATE INDEX IF NOT EXISTS index_cycle_entries_patientId ON cycle_entries(patientId)")
        db.execSQL("CREATE TABLE IF NOT EXISTS branch_assessments (assessmentId TEXT NOT NULL, patientId TEXT NOT NULL, branchId TEXT NOT NULL, riskScore REAL NOT NULL, uncertaintyBand TEXT NOT NULL, topDrivers TEXT NOT NULL, inputSummary TEXT NOT NULL, createdAt INTEGER NOT NULL, PRIMARY KEY(assessmentId))")
        db.execSQL("CREATE INDEX IF NOT EXISTS index_branch_assessments_patientId ON branch_assessments(patientId)")
    }
}

@Database(
    entities = [
        PatientEntity::class,
        MeasurementEntity::class,
        TimelineEntity::class,
        ReportEntity::class,
        RawSensorPacketEntity::class,
        PublicStudyEntity::class,
        SymptomLogEntity::class,
        CycleEntryEntity::class,
        BranchAssessmentEntity::class
    ],
    version = 4,
    exportSchema = false
)
abstract class PatientDatabase : RoomDatabase() {
    abstract fun patientDao(): PatientDao

    companion object {
        @Volatile
        private var INSTANCE: PatientDatabase? = null

        fun getInstance(context: Context): PatientDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    PatientDatabase::class.java,
                    "endo_twin_patient_v10.db"
                )
                    .addMigrations(MIGRATION_2_3, MIGRATION_3_4)
                    .fallbackToDestructiveMigration()
                    .build()
                    .also { INSTANCE = it }
            }
        }
    }
}
