package org.chronopcos.doctor.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * ENDO-TWIN NEXUS V10.0 — Doctor Clinical Workstation Bio-Telemetry Dark Theme (Stitch Edition)
 */
private val BioTelemetryDoctorColors = darkColorScheme(
    primary = Color(0xFF00E5FF),
    onPrimary = Color(0xFF00363D),
    primaryContainer = Color(0xFF004F58),
    onPrimaryContainer = Color(0xFFC3F5FF),
    secondary = Color(0xFF4EDEA3),
    onSecondary = Color(0xFF003824),
    secondaryContainer = Color(0xFF005236),
    onSecondaryContainer = Color(0xFF6FFBBE),
    tertiary = Color(0xFF818CF8),
    onTertiary = Color(0xFF1000A9),
    tertiaryContainer = Color(0xFF2F2EBE),
    onTertiaryContainer = Color(0xFFE1E0FF),
    background = Color(0xFF0A0F18),
    onBackground = Color(0xFFDEE2F0),
    surface = Color(0xFF0F172A),
    onSurface = Color(0xFFDEE2F0),
    surfaceVariant = Color(0xFF171C25),
    onSurfaceVariant = Color(0xFFBAC9CC),
    outline = Color(0xFF3B494C),
    error = Color(0xFFF43F5E),
    onError = Color(0xFF690005)
)

private val ClinicalTypography = Typography().run {
    copy(
        headlineLarge = headlineLarge.copy(fontWeight = FontWeight.Bold),
        headlineMedium = headlineMedium.copy(fontWeight = FontWeight.Bold),
        headlineSmall = headlineSmall.copy(fontWeight = FontWeight.Bold),
        titleLarge = titleLarge.copy(fontWeight = FontWeight.SemiBold),
        titleMedium = titleMedium.copy(fontWeight = FontWeight.SemiBold),
        labelLarge = labelLarge.copy(fontWeight = FontWeight.Bold),
        bodyLarge = bodyLarge.copy(lineHeight = 22.sp),
        bodyMedium = bodyMedium.copy(lineHeight = 19.sp)
    )
}

private val ClinicalShapes = Shapes(
    extraSmall = RoundedCornerShape(4.dp),
    small = RoundedCornerShape(6.dp),
    medium = RoundedCornerShape(8.dp),
    large = RoundedCornerShape(10.dp),
    extraLarge = RoundedCornerShape(12.dp)
)

object EndoTwinSemanticColors {
    val live = Color(0xFF4EDEA3)
    val demo = Color(0xFFF59E0B)
    val measured = Color(0xFF00E5FF)
    val derived = Color(0xFF818CF8)
    val model = Color(0xFF6366F1)
    val unavailable = Color(0xFF849396)
    val error = Color(0xFFF43F5E)
}

@Composable
fun EndoTwinTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = BioTelemetryDoctorColors,
        typography = ClinicalTypography,
        shapes = ClinicalShapes,
        content = content
    )
}
