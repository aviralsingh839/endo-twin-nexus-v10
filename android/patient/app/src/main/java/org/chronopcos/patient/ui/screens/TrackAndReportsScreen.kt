package org.chronopcos.patient.ui.screens

import android.content.Intent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import org.chronopcos.patient.data.database.BranchAssessmentEntity
import org.chronopcos.patient.data.database.CycleEntryEntity
import org.chronopcos.patient.data.database.PatientDatabase
import org.chronopcos.patient.data.database.SymptomLogEntity
import org.chronopcos.patient.export.FhirExportBuilder
import org.chronopcos.patient.ui.theme.EndoTwinSemanticColors
import java.util.UUID

private enum class TrackSection(val label: String) {
    CYCLE("28-Day Cycle"),
    SYMPTOMS("Symptoms"),
    ULTRASOUND("Ultrasound & Labs"),
    REPORTS("Reports & FHIR")
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TrackAndReportsScreen(patientId: String) {
    val context = LocalContext.current
    val db = remember { PatientDatabase.getInstance(context) }
    val scope = rememberCoroutineScope()

    var section by remember { mutableStateOf(TrackSection.CYCLE) }
    var cycleEntries by remember { mutableStateOf<List<CycleEntryEntity>>(emptyList()) }
    var symptomLogs by remember { mutableStateOf<List<SymptomLogEntity>>(emptyList()) }
    var assessments by remember { mutableStateOf<List<BranchAssessmentEntity>>(emptyList()) }
    var statusMsg by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(patientId) {
        cycleEntries = db.patientDao().getCycleEntries(patientId)
        symptomLogs = db.patientDao().getSymptomLogs(patientId)
        assessments = db.patientDao().getBranchAssessments(patientId)
    }

    // Cycle state (blank until user enters real values)
    var selectedDay by remember { mutableStateOf(1) }
    var cycleEventType by remember { mutableStateOf("period_start") }
    var bbtInput by remember { mutableStateOf("") }
    var cycleNotes by remember { mutableStateOf("") }

    // Symptom state
    val symptomTypes = listOf("Pelvic Cramps", "Fatigue", "Acne / Androgen", "Mood Shift", "Dizziness / POTS", "Bloating", "Sleep Disruption", "Headache")
    var selectedSymptom by remember { mutableStateOf(symptomTypes.first()) }
    var severity by remember { mutableStateOf(5f) }
    var symptomNotes by remember { mutableStateOf("") }

    // Ultrasound & Labs state (blank until user enters real clinical report values)
    var selectedImageUri by remember { mutableStateOf<String?>(null) }
    var usFollicles by remember { mutableStateOf("") }
    var usVolume by remember { mutableStateOf("") }
    var labAmh by remember { mutableStateOf("") }
    var labTsh by remember { mutableStateOf("") }
    val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            selectedImageUri = uri.toString()
            statusMsg = "Ultrasound scan attached locally (IMAGE_DERIVED — never uploaded)."
        }
    }

    // FHIR export launcher
    val fhirExportLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        if (uri != null) {
            scope.launch {
                val bundle = FhirExportBuilder.buildFhirR4Bundle(patientId, assessments, cycleEntries, symptomLogs)
                context.contentResolver.openOutputStream(uri)?.use { it.write(bundle.toByteArray(Charsets.UTF_8)) }
                statusMsg = "Exported FHIR R4 JSON bundle successfully!"
            }
        }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item {
            SectionHeader(
                title = "Cycle, Symptoms & Clinical Reports",
                subtitle = "100% offline Room SQLite storage • FHIR R4 ready"
            )
        }

        item {
            Row(
                modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                TrackSection.entries.forEach { s ->
                    FilterChip(
                        selected = section == s,
                        onClick = { section = s; statusMsg = null },
                        label = { Text(s.label, fontWeight = FontWeight.SemiBold) }
                    )
                }
            }
        }

        statusMsg?.let { msg ->
            item {
                Card(
                    shape = RoundedCornerShape(12.dp),
                    colors = CardDefaults.cardColors(containerColor = EndoTwinSemanticColors.live.copy(alpha = 0.14f)),
                    border = BorderStroke(1.dp, EndoTwinSemanticColors.live.copy(alpha = 0.4f))
                ) {
                    Text(msg, Modifier.padding(12.dp), style = MaterialTheme.typography.bodySmall, color = EndoTwinSemanticColors.live, fontWeight = FontWeight.SemiBold)
                }
            }
        }

        when (section) {
            TrackSection.CYCLE -> {
                item {
                    Card(
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            val phase = when (selectedDay) {
                                in 1..5 -> "Menstrual Phase (Days 1–5)" to EndoTwinSemanticColors.endometriosis
                                in 6..12 -> "Follicular Phase (Days 6–12)" to EndoTwinSemanticColors.pcos
                                in 13..16 -> "Ovulatory Window (Days 13–16)" to EndoTwinSemanticColors.pots
                                else -> "Luteal Phase (Days 17–28)" to EndoTwinSemanticColors.diabetes
                            }
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                Text("Day $selectedDay of 28", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold)
                                ProvenanceChip(phase.first, phase.second)
                            }

                            // 28-day interactive grid (4 rows x 7 cols)
                            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                for (row in 0 until 4) {
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                        for (col in 1..7) {
                                            val day = row * 7 + col
                                            val phaseColor = when (day) {
                                                in 1..5 -> EndoTwinSemanticColors.endometriosis
                                                in 6..12 -> EndoTwinSemanticColors.pcos
                                                in 13..16 -> EndoTwinSemanticColors.pots
                                                else -> EndoTwinSemanticColors.diabetes
                                            }
                                            val isSel = day == selectedDay
                                            Box(
                                                modifier = Modifier
                                                    .weight(1f)
                                                    .aspectRatio(1f)
                                                    .clip(CircleShape)
                                                    .background(if (isSel) phaseColor else phaseColor.copy(alpha = 0.16f))
                                                    .clickable { selectedDay = day },
                                                contentAlignment = Alignment.Center
                                            ) {
                                                Text(
                                                    "$day",
                                                    style = MaterialTheme.typography.labelMedium,
                                                    fontWeight = if (isSel) FontWeight.ExtraBold else FontWeight.Medium,
                                                    color = if (isSel) Color.White else MaterialTheme.colorScheme.onSurface
                                                )
                                            }
                                        }
                                    }
                                }
                            }

                            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf("period_start" to "Period Start", "period_end" to "Period End", "ovulation" to "Ovulation", "bbt_log" to "BBT Only").forEach { (id, label) ->
                                    FilterChip(selected = cycleEventType == id, onClick = { cycleEventType = id }, label = { Text(label) })
                                }
                            }

                            OutlinedTextField(bbtInput, { bbtInput = it }, label = { Text("Basal Body Temp (°C)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                            OutlinedTextField(cycleNotes, { cycleNotes = it }, label = { Text("Notes (optional)") }, singleLine = true, modifier = Modifier.fillMaxWidth())

                            Button(
                                onClick = {
                                    scope.launch {
                                        db.patientDao().insertCycleEntry(
                                            CycleEntryEntity(
                                                entryId = "cyc_${UUID.randomUUID().toString().take(8)}",
                                                patientId = patientId,
                                                eventType = cycleEventType,
                                                cycleDay = selectedDay,
                                                bbtCelsius = bbtInput.toDoubleOrNull(),
                                                notes = cycleNotes.trim(),
                                                recordedAt = System.currentTimeMillis()
                                            )
                                        )
                                        cycleEntries = db.patientDao().getCycleEntries(patientId)
                                        cycleNotes = ""
                                        statusMsg = "Logged Day $selectedDay ($cycleEventType) to local SQLite!"
                                    }
                                },
                                modifier = Modifier.fillMaxWidth()
                            ) { Text("Log Cycle Event") }
                        }
                    }
                }
                items(cycleEntries.take(8)) { c ->
                    Card(shape = RoundedCornerShape(14.dp), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.6f))) {
                        Row(Modifier.padding(12.dp).fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Column {
                                Text("Day ${c.cycleDay} • ${c.eventType.replace('_', ' ').uppercase()}", fontWeight = FontWeight.Bold)
                                Text("BBT: ${c.bbtCelsius?.let { String.format("%.2f °C", it) } ?: "—"} ${if (c.notes.isNotBlank()) "• ${c.notes}" else ""}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            ProvenanceChip("USER-ENTERED", EndoTwinSemanticColors.pcos)
                        }
                    }
                }
            }

            TrackSection.SYMPTOMS -> {
                item {
                    Card(
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            Text("Log Symptom Entry", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                symptomTypes.forEach { st ->
                                    FilterChip(selected = selectedSymptom == st, onClick = { selectedSymptom = st }, label = { Text(st) })
                                }
                            }
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text("Severity", style = MaterialTheme.typography.bodyMedium)
                                Text("${severity.toInt()} / 10", fontWeight = FontWeight.Bold, color = EndoTwinSemanticColors.endometriosis)
                            }
                            Slider(value = severity, onValueChange = { severity = it }, valueRange = 1f..10f, steps = 8)
                            OutlinedTextField(symptomNotes, { symptomNotes = it }, label = { Text("Context / triggers") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                            Button(
                                onClick = {
                                    scope.launch {
                                        db.patientDao().insertSymptomLog(
                                            SymptomLogEntity(
                                                logId = "sym_${UUID.randomUUID().toString().take(8)}",
                                                patientId = patientId,
                                                symptomType = selectedSymptom,
                                                severity = severity.toInt(),
                                                cycleDay = selectedDay,
                                                notes = symptomNotes.trim(),
                                                loggedAt = System.currentTimeMillis()
                                            )
                                        )
                                        symptomLogs = db.patientDao().getSymptomLogs(patientId)
                                        symptomNotes = ""
                                        statusMsg = "Saved $selectedSymptom (${severity.toInt()}/10) to SQLite!"
                                    }
                                },
                                modifier = Modifier.fillMaxWidth()
                            ) { Text("Save Symptom Log") }
                        }
                    }
                }
                items(symptomLogs.take(10)) { s ->
                    Card(shape = RoundedCornerShape(14.dp), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.6f))) {
                        Row(Modifier.padding(12.dp).fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text("${s.symptomType} • ${s.severity}/10", fontWeight = FontWeight.Bold)
                                if (s.notes.isNotBlank()) Text(s.notes, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            ProvenanceChip("DAY ${s.cycleDay ?: "—"}", EndoTwinSemanticColors.endometriosis)
                        }
                    }
                }
            }

            TrackSection.ULTRASOUND -> {
                item {
                    Card(
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Icon(Icons.Outlined.ImageSearch, null, tint = MaterialTheme.colorScheme.primary)
                                Text("Ultrasound & Hormone Lab Entry", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                            }
                            Text("Attach an ultrasound image locally on-device and record clinical report values (strictly USER-ENTERED / IMAGE_DERIVED).", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            OutlinedButton(onClick = { imagePicker.launch("image/*") }, modifier = Modifier.fillMaxWidth()) {
                                Icon(Icons.Outlined.UploadFile, null, modifier = Modifier.size(18.dp))
                                Spacer(Modifier.width(8.dp))
                                Text(if (selectedImageUri == null) "Attach Local Ultrasound Image" else "Ultrasound Attached ✓ (Change)")
                            }
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                OutlinedTextField(usFollicles, { usFollicles = it }, label = { Text("Follicles/ovary") }, singleLine = true, modifier = Modifier.weight(1f))
                                OutlinedTextField(usVolume, { usVolume = it }, label = { Text("Ovarian vol (mL)") }, singleLine = true, modifier = Modifier.weight(1f))
                            }
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                OutlinedTextField(labAmh, { labAmh = it }, label = { Text("AMH (ng/mL)") }, singleLine = true, modifier = Modifier.weight(1f))
                                OutlinedTextField(labTsh, { labTsh = it }, label = { Text("TSH (mIU/L)") }, singleLine = true, modifier = Modifier.weight(1f))
                            }
                            val pcomFlag = (usFollicles.toIntOrNull() ?: 0) >= 20 || (usVolume.toDoubleOrNull() ?: 0.0) >= 10.0
                            ProvenanceChip(
                                if (pcomFlag) "Rotterdam 2023 PCOM threshold met (review with OB-GYN)" else "Below Rotterdam 2023 PCOM threshold",
                                if (pcomFlag) EndoTwinSemanticColors.endometriosis else EndoTwinSemanticColors.live
                            )
                        }
                    }
                }
            }

            TrackSection.REPORTS -> {
                item {
                    Card(
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            Text("Clinician Reports & FHIR R4 Export", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                            Text("Stored locally for $patientId: ${assessments.size} branch screenings • ${cycleEntries.size} cycle logs • ${symptomLogs.size} symptoms.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)

                            Button(
                                onClick = { fhirExportLauncher.launch("endo_twin_${patientId}_fhir_r4.json") },
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Icon(Icons.Outlined.Code, null, modifier = Modifier.size(18.dp))
                                Spacer(Modifier.width(8.dp))
                                Text("Export FHIR R4 JSON Bundle")
                            }

                            OutlinedButton(
                                onClick = {
                                    val summary = FhirExportBuilder.buildTextSummary(patientId, assessments, cycleEntries, symptomLogs)
                                    val shareIntent = Intent(Intent.ACTION_SEND).apply {
                                        type = "text/plain"
                                        putExtra(Intent.EXTRA_SUBJECT, "ENDO-TWIN NEXUS Personal Summary ($patientId)")
                                        putExtra(Intent.EXTRA_TEXT, summary)
                                    }
                                    context.startActivity(Intent.createChooser(shareIntent, "Share ENDO-TWIN Summary"))
                                },
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Icon(Icons.Outlined.Share, null, modifier = Modifier.size(18.dp))
                                Spacer(Modifier.width(8.dp))
                                Text("Share Doctor / Clinician Summary")
                            }
                        }
                    }
                }
            }
        }

        item { HonestDisclaimerCard() }
    }
}
