package org.chronopcos.patient.ui.screens

import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.Send
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import org.chronopcos.patient.network.ChatMessage
import org.chronopcos.patient.network.GeminiChatClient
import org.chronopcos.patient.ui.theme.EndoTwinSemanticColors

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GeminiChatScreen() {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("endo_twin_prefs", Context.MODE_PRIVATE) }
    val scope = rememberCoroutineScope()
    val listState = rememberLazyListState()

    var vercelUrl by remember { mutableStateOf(prefs.getString("vercel_url", GeminiChatClient.DEFAULT_VERCEL_URL) ?: GeminiChatClient.DEFAULT_VERCEL_URL) }
    var showSettings by remember { mutableStateOf(false) }
    var draftUrl by remember { mutableStateOf(vercelUrl) }

    var input by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(false) }
    val messages = remember {
        mutableStateListOf(
            ChatMessage(
                role = "model",
                text = "Hi! I'm your ENDO-TWIN NEXUS AI assistant. Ask me about PCOS (Rotterdam 2023), Endometriosis, Thyroid, Diabetes, POTS, your 28-day Digital Twin, or pairing the ESP32-S3 wearable.",
                badge = "READY · VERCEL GEMINI PROXY"
            )
        )
    }

    fun send(text: String) {
        val clean = text.trim()
        if (clean.isEmpty() || loading) return
        input = ""
        messages.add(ChatMessage(role = "user", text = clean))
        loading = true
        scope.launch {
            listState.animateScrollToItem(messages.lastIndex)
            val result = GeminiChatClient.sendMessage(
                baseUrl = vercelUrl,
                message = clean,
                history = messages.dropLast(1)
            )
            messages.add(
                ChatMessage(
                    role = "model",
                    text = result.reply,
                    badge = if (result.isLive) "✨ GEMINI AI (${result.model.uppercase()}) · LIVE" else "OFFLINE TWIN FALLBACK"
                )
            )
            loading = false
            listState.animateScrollToItem(messages.lastIndex)
        }
    }

    if (showSettings) {
        AlertDialog(
            onDismissRequest = { showSettings = false },
            title = { Text("Gemini Proxy Settings") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Enter your deployed Vercel URL (the app calls /api/chat — no API key is ever stored in the APK).", style = MaterialTheme.typography.bodySmall)
                    OutlinedTextField(
                        value = draftUrl,
                        onValueChange = { draftUrl = it },
                        label = { Text("Vercel Base URL") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            },
            confirmButton = {
                Button(onClick = {
                    vercelUrl = draftUrl.trim().ifBlank { GeminiChatClient.DEFAULT_VERCEL_URL }
                    prefs.edit().putString("vercel_url", vercelUrl).apply()
                    showSettings = false
                }) { Text("Save") }
            },
            dismissButton = { TextButton(onClick = { showSettings = false }) { Text("Cancel") } }
        )
    }

    Column(Modifier.fillMaxSize().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Column {
                Text("Ask the Digital Twin", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold)
                Text("Powered by Gemini via your Vercel /api/chat", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            IconButton(onClick = { draftUrl = vercelUrl; showSettings = true }) {
                Icon(Icons.Outlined.Settings, contentDescription = "Configure Vercel URL")
            }
        }

        // Quick prompt chips
        Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf(
                "Explain Rotterdam 2023 PCOS",
                "How does the 28-day twin work?",
                "PCOS vs Endometriosis",
                "How to pair ESP32-S3 BLE?"
            ).forEach { prompt ->
                AssistChip(
                    onClick = { send(prompt) },
                    label = { Text(prompt, style = MaterialTheme.typography.labelMedium) },
                    leadingIcon = { Icon(Icons.Outlined.AutoAwesome, null, modifier = Modifier.size(16.dp)) }
                )
            }
        }

        // Chat messages
        LazyColumn(
            state = listState,
            modifier = Modifier.weight(1f).fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            items(messages) { msg ->
                val isUser = msg.role == "user"
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = if (isUser) Arrangement.End else Arrangement.Start
                ) {
                    Card(
                        modifier = Modifier.widthIn(max = 310.dp),
                        shape = RoundedCornerShape(
                            topStart = 18.dp,
                            topEnd = 18.dp,
                            bottomStart = if (isUser) 18.dp else 4.dp,
                            bottomEnd = if (isUser) 4.dp else 18.dp
                        ),
                        colors = CardDefaults.cardColors(
                            containerColor = if (isUser) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surface
                        ),
                        border = if (isUser) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
                    ) {
                        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            if (!isUser && msg.badge.isNotBlank()) {
                                Text(
                                    msg.badge,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = if (msg.badge.contains("LIVE")) EndoTwinSemanticColors.pcos else MaterialTheme.colorScheme.onSurfaceVariant,
                                    fontWeight = FontWeight.Bold
                                )
                            }
                            Text(
                                msg.text,
                                style = MaterialTheme.typography.bodyMedium,
                                color = if (isUser) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface
                            )
                        }
                    }
                }
            }
            if (loading) {
                item {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                        Text("Thinking with Gemini…", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }

        // Composer
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = input,
                onValueChange = { input = it },
                placeholder = { Text("Ask anything about ENDO-TWIN…") },
                singleLine = true,
                shape = RoundedCornerShape(999.dp),
                modifier = Modifier.weight(1f)
            )
            FilledIconButton(
                onClick = { send(input) },
                enabled = input.isNotBlank() && !loading
            ) {
                Icon(Icons.Outlined.Send, contentDescription = "Send")
            }
        }
    }
}
