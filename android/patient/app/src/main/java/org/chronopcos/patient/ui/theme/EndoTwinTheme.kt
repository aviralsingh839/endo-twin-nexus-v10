package org.chronopcos.patient.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * ENDO-TWIN NEXUS V10.0 — Bio-Telemetry Twin Core Design System (Stitch Edition)
 * Mirrors the exact dark-mode clinical void (#0a0f18), primary telemetry cyan (#00e5ff),
 * vitality emerald (#4edea3), and twin modeling indigo (#6366f1) from DESIGN.md.
 */
private val BioTelemetryDarkColors = darkColorScheme(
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
    onError = Color(0xFF690005),
    errorContainer = Color(0xFF93000A),
    onErrorContainer = Color(0xFFFFDAD6)
)

private val ClinicalLightColors = lightColorScheme(
    primary = Color(0xFF006875),
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFF9CF0FF),
    onPrimaryContainer = Color(0xFF001F24),
    secondary = Color(0xFF006C4C),
    onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFF6FFBBE),
    onSecondaryContainer = Color(0xFF002113),
    tertiary = Color(0xFF4344D1),
    onTertiary = Color(0xFFFFFFFF),
    tertiaryContainer = Color(0xFFE1E0FF),
    onTertiaryContainer = Color(0xFF07006C),
    background = Color(0xFFF4F8FA),
    onBackground = Color(0xFF0F172A),
    surface = Color(0xFFFFFFFF),
    onSurface = Color(0xFF0F172A),
    surfaceVariant = Color(0xFFE6EEF2),
    onSurfaceVariant = Color(0xFF475569),
    outline = Color(0xFFCBD5E1),
    error = Color(0xFFE11D48),
    onError = Color(0xFFFFFFFF),
    errorContainer = Color(0xFFFFE4E6),
    onErrorContainer = Color(0xFF881337)
)

private val EndoTypography = Typography().run {
    copy(
        headlineLarge = headlineLarge.copy(fontWeight = FontWeight.ExtraBold, letterSpacing = (-0.5).sp),
        headlineMedium = headlineMedium.copy(fontWeight = FontWeight.Bold, letterSpacing = (-0.3).sp),
        headlineSmall = headlineSmall.copy(fontWeight = FontWeight.Bold),
        titleLarge = titleLarge.copy(fontWeight = FontWeight.Bold),
        titleMedium = titleMedium.copy(fontWeight = FontWeight.SemiBold),
        labelLarge = labelLarge.copy(fontWeight = FontWeight.Bold),
        bodyLarge = bodyLarge.copy(lineHeight = 22.sp),
        bodyMedium = bodyMedium.copy(lineHeight = 19.sp)
    )
}

private val EndoShapes = Shapes(
    extraSmall = RoundedCornerShape(4.dp),
    small = RoundedCornerShape(6.dp),
    medium = RoundedCornerShape(8.dp),
    large = RoundedCornerShape(12.dp),
    extraLarge = RoundedCornerShape(16.dp)
)

object EndoTwinSemanticColors {
    val live = Color(0xFF4EDEA3)
    val demo = Color(0xFFF59E0B)
    val measured = Color(0xFF00E5FF)
    val derived = Color(0xFF818CF8)
    val model = Color(0xFF6366F1)
    val unavailable = Color(0xFF849396)
    val error = Color(0xFFF43F5E)

    // 5 Disease Branch Accents (Bio-Telemetry Twin Core)
    val pcos = Color(0xFF00E5FF)
    val endometriosis = Color(0xFFF43F5E)
    val thyroid = Color(0xFF38BDF8)
    val diabetes = Color(0xFF4EDEA3)
    val pots = Color(0xFF818CF8)
}

@Composable
fun EndoTwinTheme(
    darkTheme: Boolean = true,
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) BioTelemetryDarkColors else ClinicalLightColors,
        typography = EndoTypography,
        shapes = EndoShapes,
        content = content
    )
}
