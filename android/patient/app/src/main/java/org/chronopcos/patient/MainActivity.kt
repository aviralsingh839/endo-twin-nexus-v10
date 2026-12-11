@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package org.chronopcos.patient

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavDestination.Companion.hierarchy
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import org.chronopcos.patient.data.database.BranchAssessmentEntity
import org.chronopcos.patient.data.database.PatientDatabase
import org.chronopcos.patient.network.CloudSession
import org.chronopcos.patient.network.CloudSyncClient
import org.chronopcos.patient.ui.screens.*
import org.chronopcos.patient.ui.theme.EndoTwinSemanticColors
import org.chronopcos.patient.ui.theme.EndoTwinTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            val prefs = remember { getSharedPreferences("endo_twin_prefs", Context.MODE_PRIVATE) }
            var darkTheme by remember { mutableStateOf(prefs.getBoolean("dark_theme", true)) }
            var cloudSession by remember { mutableStateOf(CloudSyncClient.loadSession(this)) }
            val localPatientId = remember {
                prefs.getString("patient_id", null) ?: "PT-LOCAL-01".also {
                    prefs.edit().putString("patient_id", it).apply()
                }
            }
            val activePatientId = cloudSession?.patientId ?: localPatientId

            EndoTwinTheme(darkTheme = darkTheme) {
                EndoTwinPatientRoot(
                    patientId = activePatientId,
                    cloudSession = cloudSession,
                    onCloudSessionChanged = { cloudSession = it },
                    darkTheme = darkTheme,
                    onToggleTheme = {
                        darkTheme = !darkTheme
                        prefs.edit().putBoolean("dark_theme", darkTheme).apply()
                    }
                )
            }
        }
    }
}

private enum class MainTab(val route: String, val label: String, val icon: ImageVector) {
    Home("home", "Home", Icons.Outlined.Home),
    Branches("branches", "Branches", Icons.Outlined.Biotech),
    Track("track", "Track", Icons.Outlined.CalendarMonth),
    Wearable("wearable", "Wearable", Icons.Outlined.Bluetooth),
    Chat("chat", "AI Chat", Icons.Outlined.AutoAwesome)
}

@Composable
private fun EndoTwinPatientRoot(
    patientId: String,
    cloudSession: CloudSession?,
    onCloudSessionChanged: (CloudSession?) -> Unit,
    darkTheme: Boolean,
    onToggleTheme: () -> Unit
) {
    val nav = rememberNavController()
    val current = nav.currentBackStackEntryAsState().value?.destination
    val tabs = MainTab.entries
    var showCloudDialog by remember { mutableStateOf(false) }

    if (showCloudDialog) {
        CloudAccountDialog(
            currentSession = cloudSession,
            onDismiss = { showCloudDialog = false },
            onSessionChanged = onCloudSessionChanged
        )
    }

    fun goTo(tab: MainTab) {
        nav.navigate(tab.route) {
            popUpTo(nav.graph.startDestinationId) { saveState = true }
            launchSingleTop = true
            restoreState = true
        }
    }

    BoxWithConstraints(Modifier.fillMaxSize()) {
        val wide = maxWidth >= 700.dp
        Scaffold(
            containerColor = MaterialTheme.colorScheme.background,
            topBar = {
                TopAppBar(
                    title = {
                        Column(verticalArrangement = Arrangement.spacedBy(1.dp)) {
                            Text("ENDO-TWIN NEXUS", fontWeight = FontWeight.ExtraBold, letterSpacing = 0.5.sp)
                            Text(
                                if (cloudSession != null) "☁️ @${cloudSession.username} • $patientId" else "V10.0 Local Mode • $patientId",
                                style = MaterialTheme.typography.labelSmall,
                                color = if (cloudSession != null) EndoTwinSemanticColors.live else MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    },
                    actions = {
                        FilledTonalIconButton(onClick = { showCloudDialog = true }) {
                            Icon(
                                imageVector = if (cloudSession != null) Icons.Outlined.CloudDone else Icons.Outlined.CloudOff,
                                contentDescription = "Cloud Sync Account",
                                tint = if (cloudSession != null) EndoTwinSemanticColors.live else MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                        Spacer(Modifier.width(4.dp))
                        FilledTonalIconButton(onClick = onToggleTheme) {
                            Icon(
                                imageVector = if (darkTheme) Icons.Outlined.LightMode else Icons.Outlined.DarkMode,
                                contentDescription = if (darkTheme) "Switch to Pastel Light" else "Switch to Velvet Dark"
                            )
                        }
                        Spacer(Modifier.width(8.dp))
                    },
                    colors = TopAppBarDefaults.topAppBarColors(
                        containerColor = MaterialTheme.colorScheme.surface,
                        titleContentColor = MaterialTheme.colorScheme.onSurface
                    )
                )
            },
            bottomBar = {
                if (!wide) {
                    NavigationBar(containerColor = MaterialTheme.colorScheme.surface) {
                        tabs.forEach { tab ->
                            val selected = current?.hierarchy?.any { it.route == tab.route } == true
                            NavigationBarItem(
                                selected = selected,
                                onClick = { goTo(tab) },
                                icon = { Icon(tab.icon, contentDescription = tab.label) },
                                label = { Text(tab.label, fontSize = 11.sp, maxLines = 1) }
                            )
                        }
                    }
                }
            }
        ) { padding ->
            Row(Modifier.fillMaxSize().padding(padding)) {
                if (wide) {
                    NavigationRail(containerColor = MaterialTheme.colorScheme.surface) {
                        tabs.forEach { tab ->
                            val selected = current?.hierarchy?.any { it.route == tab.route } == true
                            NavigationRailItem(
                                selected = selected,
                                onClick = { goTo(tab) },
                                icon = { Icon(tab.icon, contentDescription = tab.label) },
                                label = { Text(tab.label, fontSize = 10.sp) }
                            )
                        }
                    }
                }

                NavHost(
                    navController = nav,
                    startDestination = MainTab.Home.route,
                    modifier = Modifier.weight(1f)
                ) {
                    composable(MainTab.Home.route) {
                        PatientDashboardHome(
                            patientId = patientId,
                            cloudSession = cloudSession,
                            onOpenCloudLogin = { showCloudDialog = true },
                            onNavigate = ::goTo,
                            onOpenResearch = { nav.navigate(org.chronopcos.patient.extensions.RESEARCH_ROUTE) }
                        )
                    }
                    if (org.chronopcos.patient.extensions.ExtFlag.ENDO_EXT) {
                        composable(org.chronopcos.patient.extensions.RESEARCH_ROUTE) {
                            org.chronopcos.patient.extensions.ResearchExtensionsScreen()
                        }
                    }
                    composable(MainTab.Branches.route) { DiseaseBranchesScreen(patientId, cloudSession) }
                    composable(MainTab.Track.route) { TrackAndReportsScreen(patientId) }
                    composable(MainTab.Wearable.route) { WearableAndStudyScreen(patientId, cloudSession) }
                    composable(MainTab.Chat.route) { GeminiChatScreen() }
                }
            }
        }
    }
}

@Composable
private fun PatientDashboardHome(
    patientId: String,
    cloudSession: CloudSession?,
    onOpenCloudLogin: () -> Unit,
    onNavigate: (MainTab) -> Unit,
    onOpenResearch: () -> Unit = {}
) {
    val context = LocalContext.current
    val db = remember { PatientDatabase.getInstance(context) }

    var assessments by remember { mutableStateOf<List<BranchAssessmentEntity>>(emptyList()) }
    var cycleCount by remember { mutableStateOf(0) }
    var symptomCount by remember { mutableStateOf(0) }
    var packetCount by remember { mutableStateOf(0) }

    LaunchedEffect(patientId) {
        assessments = db.patientDao().getBranchAssessments(patientId)
        cycleCount = db.patientDao().getCycleEntries(patientId).size
        symptomCount = db.patientDao().getSymptomLogs(patientId).size
        packetCount = db.patientDao().getRawPackets(patientId).size
    }

    val latestByBranch = remember(assessments) {
        assessments.groupBy { it.branchId }.mapValues { it.value.first() }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        // Lavender Hero Card
        item {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(24.dp))
                    .background(
                        Brush.linearGradient(
                            colors = listOf(
                                MaterialTheme.colorScheme.primaryContainer,
                                MaterialTheme.colorScheme.secondaryContainer
                            )
                        )
                    )
                    .padding(18.dp)
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        ProvenanceChip("LOCAL-FIRST SQLITE", MaterialTheme.colorScheme.primary)
                        ProvenanceChip("GEMINI AI READY", EndoTwinSemanticColors.endometriosis)
                    }
                    Text(
                        "Your 28-Day Digital Hormone Twin",
                        style = MaterialTheme.typography.headlineSmall,
                        fontWeight = FontWeight.ExtraBold,
                        color = MaterialTheme.colorScheme.onPrimaryContainer
                    )
                    Text(
                        "All 5 endocrine branches, cycle & symptom tracking, ESP32-S3 BLE telemetry, FHIR R4 export, and live Gemini guidance — privately on your phone.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onPrimaryContainer.copy(alpha = 0.85f)
                    )
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = { onNavigate(MainTab.Wearable) }, modifier = Modifier.weight(1f)) {
                            Icon(Icons.Outlined.Bluetooth, null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Pair ESP32-S3")
                        }
                        FilledTonalButton(onClick = { onNavigate(MainTab.Chat) }, modifier = Modifier.weight(1f)) {
                            Icon(Icons.Outlined.AutoAwesome, null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Ask AI Twin")
                        }
                    }
                    if (org.chronopcos.patient.extensions.ExtFlag.ENDO_EXT) {
                        TextButton(onClick = onOpenResearch, modifier = Modifier.fillMaxWidth()) {
                            Text("Research Extensions (experimental)")
                        }
                    }
                }
            }
        }

        // Cloud Sync & PC Self-Learned Baseline Card
        item {
            Card(
                modifier = Modifier.fillMaxWidth().clickable { onOpenCloudLogin() },
                shape = RoundedCornerShape(18.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                border = BorderStroke(1.dp, if (cloudSession != null) EndoTwinSemanticColors.live.copy(alpha = 0.5f) else MaterialTheme.colorScheme.primary.copy(alpha = 0.45f))
            ) {
                Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Icon(
                        imageVector = if (cloudSession != null) Icons.Outlined.CloudDone else Icons.Outlined.CloudUpload,
                        contentDescription = null,
                        tint = if (cloudSession != null) EndoTwinSemanticColors.live else MaterialTheme.colorScheme.primary
                    )
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text(
                            if (cloudSession != null) "Connected to Cloud Twin (@${cloudSession.username})" else "Log In to Sync PC Self-Learned Profile",
                            style = MaterialTheme.typography.titleSmall,
                            fontWeight = FontWeight.Bold
                        )
                        Text(
                            cloudSession?.baselineSummary ?: "Tap to log in with your PC username & password for remote Doctor sync",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                    ProvenanceChip(if (cloudSession != null) "SYNCED" else "LOGIN", if (cloudSession != null) EndoTwinSemanticColors.live else MaterialTheme.colorScheme.primary)
                }
            }
        }

        // Local SQLite Stats Row
        item {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatTile("Screenings", assessments.size.toString(), EndoTwinSemanticColors.pcos, Modifier.weight(1f))
                StatTile("Cycle Logs", cycleCount.toString(), EndoTwinSemanticColors.endometriosis, Modifier.weight(1f))
                StatTile("Symptoms", symptomCount.toString(), EndoTwinSemanticColors.diabetes, Modifier.weight(1f))
                StatTile("BLE/TCP", packetCount.toString(), EndoTwinSemanticColors.pots, Modifier.weight(1f))
            }
        }

        // 5 Disease Branches Overview
        item {
            SectionHeader(
                title = "5 Endocrine Disease Branches",
                subtitle = "Tap any branch to run explainable screening + SHAP drivers"
            )
        }

        item {
            val branches = listOf(
                Triple("pcos", "PCOS (Rotterdam 2023)", EndoTwinSemanticColors.pcos),
                Triple("endometriosis", "Endometriosis", EndoTwinSemanticColors.endometriosis),
                Triple("thyroid", "Thyroid Axis", EndoTwinSemanticColors.thyroid),
                Triple("diabetes", "Diabetes / Insulin Resistance", EndoTwinSemanticColors.diabetes),
                Triple("pots", "Autonomic POTS", EndoTwinSemanticColors.pots)
            )
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                branches.forEach { (id, name, color) ->
                    val latest = latestByBranch[id]
                    Card(
                        modifier = Modifier.fillMaxWidth().clickable { onNavigate(MainTab.Branches) },
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, color.copy(alpha = 0.4f))
                    ) {
                        Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                            Box(
                                modifier = Modifier
                                    .size(12.dp)
                                    .clip(RoundedCornerShape(99.dp))
                                    .background(color)
                            )
                            Spacer(Modifier.width(12.dp))
                            Column(Modifier.weight(1f)) {
                                Text(name, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                                Text(
                                    latest?.inputSummary ?: "No screening saved yet — tap to evaluate",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    maxLines = 1
                                )
                            }
                            ProvenanceChip(
                                label = latest?.let { "${(it.riskScore * 100).toInt()}%" } ?: "OPEN",
                                color = color
                            )
                        }
                    }
                }
            }
        }

        // Quick Actions Grid
        item {
            SectionHeader("Quick Tools", "Direct shortcuts to desktop workstation capabilities")
        }
        item {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                QuickToolCard("28-Day Cycle", "Phase wheel & BBT", Icons.Outlined.CalendarMonth, EndoTwinSemanticColors.endometriosis, Modifier.weight(1f)) {
                    onNavigate(MainTab.Track)
                }
                QuickToolCard("FHIR R4 Export", "Doctor summary", Icons.Outlined.Share, EndoTwinSemanticColors.thyroid, Modifier.weight(1f)) {
                    onNavigate(MainTab.Track)
                }
            }
        }

        item { HonestDisclaimerCard() }
    }
}

@Composable
private fun StatTile(label: String, value: String, color: Color, modifier: Modifier = Modifier) {
    Card(
        modifier = modifier,
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
    ) {
        Column(Modifier.padding(10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(value, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold, color = color)
            Text(label, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1)
        }
    }
}

@Composable
private fun QuickToolCard(title: String, subtitle: String, icon: ImageVector, color: Color, modifier: Modifier = Modifier, onClick: () -> Unit) {
    Card(
        modifier = modifier.clickable(onClick = onClick),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.7f)),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Icon(icon, contentDescription = null, tint = color)
            Text(title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
            Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
