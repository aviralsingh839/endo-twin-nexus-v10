package org.chronopcos.patient.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import org.chronopcos.patient.network.CloudSession
import org.chronopcos.patient.network.CloudSyncClient

@Composable
fun CloudAccountDialog(
    currentSession: CloudSession?,
    onDismiss: () -> Unit,
    onSessionChanged: (CloudSession?) -> Unit
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    var isRegister by remember { mutableStateOf(false) }
    var serverUrl by remember { mutableStateOf(currentSession?.serverUrl ?: CloudSyncClient.DEFAULT_CLOUD_URL) }
    var username by remember { mutableStateOf(currentSession?.username ?: "") }
    var password by remember { mutableStateOf("") }
    var displayName by remember { mutableStateOf("") }
    var doctorUsername by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }

    AlertDialog(
        onDismissRequest = { if (!busy) onDismiss() },
        title = {
            Text(
                if (currentSession != null) "Cloud Sync Account"
                else if (isRegister) "Create Cloud Patient Account"
                else "Log In to Self-Learned Profile",
                fontWeight = FontWeight.Bold
            )
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (currentSession != null) {
                    Text("Signed in as @${currentSession.username} (${currentSession.patientId})", fontWeight = FontWeight.SemiBold)
                    Text("PC Self-Learned Baseline: ${currentSession.baselineSummary}", style = MaterialTheme.typography.bodySmall)
                    Text("Server: ${currentSession.serverUrl}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                } else {
                    Text(
                        "Use the same Username & Password you entered when creating your self-learned profile on PC.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    OutlinedTextField(serverUrl, { serverUrl = it }, label = { Text("Cloud Server URL") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(username, { username = it }, label = { Text("Username") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(
                        value = password,
                        onValueChange = { password = it },
                        label = { Text("Password") },
                        singleLine = true,
                        visualTransformation = PasswordVisualTransformation(),
                        modifier = Modifier.fillMaxWidth()
                    )
                    if (isRegister) {
                        OutlinedTextField(displayName, { displayName = it }, label = { Text("Full Name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(doctorUsername, { doctorUsername = it }, label = { Text("Doctor Username (optional)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    }
                    TextButton(onClick = { isRegister = !isRegister; errorMsg = null }) {
                        Text(if (isRegister) "Already created on PC? Switch to Log In" else "New user? Create account here")
                    }
                }
                if (busy) {
                    LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
                    Text("Connecting to Render cloud server…", style = MaterialTheme.typography.labelSmall)
                }
                errorMsg?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
            }
        },
        confirmButton = {
            if (currentSession != null) {
                Button(onClick = {
                    CloudSyncClient.clearSession(context)
                    onSessionChanged(null)
                    onDismiss()
                }) { Text("Log Out") }
            } else {
                Button(
                    enabled = !busy && username.isNotBlank() && password.length >= 6,
                    onClick = {
                        busy = true
                        errorMsg = null
                        scope.launch {
                            val res = if (isRegister) {
                                CloudSyncClient.register(context, serverUrl, username, password, displayName, doctorUsername)
                            } else {
                                CloudSyncClient.login(context, serverUrl, username, password)
                            }
                            busy = false
                            res.onSuccess { sess ->
                                onSessionChanged(sess)
                                onDismiss()
                            }.onFailure { err ->
                                errorMsg = err.message ?: "Login failed"
                            }
                        }
                    }
                ) { Text(if (isRegister) "Create & Sync" else "Log In & Sync") }
            }
        },
        dismissButton = {
            TextButton(enabled = !busy, onClick = onDismiss) { Text("Close") }
        }
    )
}
