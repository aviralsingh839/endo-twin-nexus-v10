package org.chronopcos.patient.export

import org.chronopcos.patient.data.database.BranchAssessmentEntity
import org.chronopcos.patient.data.database.CycleEntryEntity
import org.chronopcos.patient.data.database.SymptomLogEntity
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone

/**
 * Generates local-first FHIR R4 JSON Bundles and human-readable clinical research summaries
 * strictly scoped to the single active patient.
 */
object FhirExportBuilder {

    private fun isoTime(ms: Long): String {
        val sdf = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US)
        sdf.timeZone = TimeZone.getTimeZone("UTC")
        return sdf.format(Date(ms))
    }

    fun buildFhirR4Bundle(
        patientId: String,
        assessments: List<BranchAssessmentEntity>,
        cycles: List<CycleEntryEntity>,
        symptoms: List<SymptomLogEntity>
    ): String {
        val entries = JSONArray()

        // Patient Resource (de-identified)
        entries.put(JSONObject().apply {
            put("resource", JSONObject().apply {
                put("resourceType", "Patient")
                put("id", patientId)
                put("active", true)
                put("meta", JSONObject().put("tag", JSONArray().put(
                    JSONObject().put("code", "RESEARCH_PROTOTYPE_NOT_MEDICAL_DEVICE")
                )))
            })
        })

        // 5-Branch Risk Screening Observations
        assessments.forEach { a ->
            entries.put(JSONObject().apply {
                put("resource", JSONObject().apply {
                    put("resourceType", "Observation")
                    put("id", a.assessmentId)
                    put("status", "preliminary")
                    put("code", JSONObject().put("text", "ENDO-TWIN ${a.branchId.uppercase()} Research Screening Index"))
                    put("subject", JSONObject().put("reference", "Patient/$patientId"))
                    put("effectiveDateTime", isoTime(a.createdAt))
                    put("valueQuantity", JSONObject().apply {
                        put("value", String.format(Locale.US, "%.2f", a.riskScore * 100.0).toDouble())
                        put("unit", "%")
                    })
                    put("note", JSONArray().put(
                        JSONObject().put("text", "Uncertainty: ${a.uncertaintyBand} | Drivers: ${a.topDrivers} | NOT a clinical diagnosis.")
                    ))
                })
            })
        }

        // Cycle Entries
        cycles.forEach { c ->
            entries.put(JSONObject().apply {
                put("resource", JSONObject().apply {
                    put("resourceType", "Observation")
                    put("id", c.entryId)
                    put("status", "final")
                    put("code", JSONObject().put("text", "Menstrual Cycle Event: ${c.eventType} (Day ${c.cycleDay})"))
                    put("subject", JSONObject().put("reference", "Patient/$patientId"))
                    put("effectiveDateTime", isoTime(c.recordedAt))
                    c.bbtCelsius?.let { bbt ->
                        put("valueQuantity", JSONObject().put("value", bbt).put("unit", "Cel"))
                    }
                })
            })
        }

        // Symptom Logs
        symptoms.forEach { s ->
            entries.put(JSONObject().apply {
                put("resource", JSONObject().apply {
                    put("resourceType", "Observation")
                    put("id", s.logId)
                    put("status", "final")
                    put("code", JSONObject().put("text", "Patient-Reported Symptom: ${s.symptomType}"))
                    put("subject", JSONObject().put("reference", "Patient/$patientId"))
                    put("effectiveDateTime", isoTime(s.loggedAt))
                    put("valueInteger", s.severity)
                })
            })
        }

        val bundle = JSONObject().apply {
            put("resourceType", "Bundle")
            put("type", "collection")
            put("timestamp", isoTime(System.currentTimeMillis()))
            put("entry", entries)
        }
        return bundle.toString(2)
    }

    fun buildTextSummary(
        patientId: String,
        assessments: List<BranchAssessmentEntity>,
        cycles: List<CycleEntryEntity>,
        symptoms: List<SymptomLogEntity>
    ): String {
        val sb = StringBuilder()
        sb.appendLine("ENDO-TWIN NEXUS V10.0 — Personal Digital Twin Summary")
        sb.appendLine("Patient ID: $patientId (Local-First SQLite)")
        sb.appendLine("Generated: ${isoTime(System.currentTimeMillis())}")
        sb.appendLine("DISCLAIMER: Research & risk-screening prototype. NOT a medical device or clinical diagnosis.")
        sb.appendLine()
        sb.appendLine("=== 5-Branch Screening History (${assessments.size}) ===")
        if (assessments.isEmpty()) {
            sb.appendLine("No branch assessments recorded yet.")
        } else {
            assessments.take(10).forEach { a ->
                sb.appendLine("- ${a.branchId.uppercase()}: ${(a.riskScore * 100).toInt()}% (${a.uncertaintyBand}) | Drivers: ${a.topDrivers}")
            }
        }
        sb.appendLine()
        sb.appendLine("=== Cycle Log (${cycles.size}) ===")
        cycles.take(10).forEach { c ->
            val bbtStr = c.bbtCelsius?.let { String.format(Locale.US, " | BBT %.2f°C", it) } ?: ""
            sb.appendLine("- Day ${c.cycleDay}: ${c.eventType}$bbtStr ${if (c.notes.isNotBlank()) "(${c.notes})" else ""}")
        }
        sb.appendLine()
        sb.appendLine("=== Recent Symptoms (${symptoms.size}) ===")
        symptoms.take(10).forEach { s ->
            sb.appendLine("- ${s.symptomType}: ${s.severity}/10 ${if (s.notes.isNotBlank()) "— ${s.notes}" else ""}")
        }
        return sb.toString()
    }
}
