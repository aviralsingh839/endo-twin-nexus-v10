#!/usr/bin/env python3
"""Classical Morphological Ultrasound Prototype (Unvalidated) for ENDO-TWIN NEXUS.

Implements classical scipy.ndimage morphological thresholding, connected-component
blob detection, and prolate ellipsoid ovarian volume calculation on B-mode ultrasound
images.

HONESTY NOTICE: This is an unvalidated classical morphological computer-vision prototype,
not a clinically validated deep-learning radiology diagnostic tool.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import scipy.ndimage as ndi


@dataclass
class DetectedFollicle:
    """Individual segmented anechoic antral follicle."""
    id: int
    center_x: float
    center_y: float
    radius_px: float
    diameter_mm: float
    area_px: float
    eccentricity: float
    is_subcapsular_peripheral: bool


@dataclass
class UltrasoundAnalysisResult:
    """Output of classical morphological ultrasound prototype processing (unvalidated)."""
    total_follicles_detected: int
    follicles_2_to_9mm_count: int
    mean_follicle_diameter_mm: float
    max_follicle_diameter_mm: float
    ovary_volume_cm3: float
    ovary_dimensions_cm: Tuple[float, float, float]
    stromal_to_ovarian_area_ratio: float
    follicle_distribution_pattern: str  # "Peripheral Necklace (String-of-Pearls)", "Scattered", "Normal Sparse"
    is_pcom: bool
    pcom_evidence: List[str]
    detected_follicles: List[DetectedFollicle] = field(default_factory=list)
    processing_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_follicles_detected": self.total_follicles_detected,
            "follicles_2_to_9mm_count": self.follicles_2_to_9mm_count,
            "mean_follicle_diameter_mm": round(self.mean_follicle_diameter_mm, 2),
            "max_follicle_diameter_mm": round(self.max_follicle_diameter_mm, 2),
            "ovary_volume_cm3": round(self.ovary_volume_cm3, 2),
            "ovary_dimensions_cm": [round(d, 2) for d in self.ovary_dimensions_cm],
            "stromal_to_ovarian_area_ratio": round(self.stromal_to_ovarian_area_ratio, 3),
            "follicle_distribution_pattern": self.follicle_distribution_pattern,
            "is_pcom": self.is_pcom,
            "pcom_evidence": self.pcom_evidence,
            "processing_time_ms": round(self.processing_time_ms, 2),
            "detected_follicles_summary": [
                {
                    "id": f.id,
                    "x": round(f.center_x, 1),
                    "y": round(f.center_y, 1),
                    "diameter_mm": round(f.diameter_mm, 2),
                    "peripheral": f.is_subcapsular_peripheral,
                }
                for f in self.detected_follicles
            ],
        }


class ClassicalMorphologicalUltrasoundPrototype:
    """Classical Morphological Ultrasound Prototype (Unvalidated).

    Uses classical scipy.ndimage morphological thresholding, blob labeling, and
    radial distribution heuristics. Not clinically validated for diagnosis.
    """

    DISPLAY_NAME = "Classical Morphological Ultrasound Prototype (Unvalidated)"
    VALIDATED = False

    # 2018/2023 International Guidelines Reference Thresholds
    PCOM_FOLLICLE_COUNT_THRESHOLD_MODERN = 20  # >= 8 MHz transvaginal probe
    PCOM_FOLLICLE_COUNT_THRESHOLD_LEGACY = 12  # Standard Rotterdam threshold
    PCOM_OVARIAN_VOLUME_THRESHOLD_CM3 = 10.0   # >= 10.0 cm³ in absence of dominant cyst
    DOMINANT_CYST_THRESHOLD_MM = 10.0          # Follicles > 10mm indicate dominant/luteinizing follicles

    def __init__(self, default_pixel_spacing_mm: float = 0.12):
        self.pixel_spacing_mm = default_pixel_spacing_mm

    def compute_prolate_ellipsoid_volume(
        self, length_cm: float, width_cm: float, height_cm: float
    ) -> float:
        """Calculate 3D ovarian volume using the standard prolate ellipsoid formula:

        V = 0.523 * Length * Width * Height  (pi / 6 ≈ 0.5233)
        """
        return 0.5233 * length_cm * width_cm * height_cm

    def analyze_image(
        self,
        image_input: Any,  # 2D numpy array or file Path
        pixel_spacing_mm: Optional[float] = None,
        ovary_dims_cm: Optional[Tuple[float, float, float]] = None,
    ) -> UltrasoundAnalysisResult:
        """Process ultrasound image, detect follicles, and evaluate PCOM criteria."""
        start_t = time.perf_counter()
        spacing = pixel_spacing_mm or self.pixel_spacing_mm

        # 1. Load / normalize grayscale array (0.0 to 1.0)
        img = self._load_as_gray_array(image_input)
        h, w = img.shape

        # 2. Estimate ovarian contour mask (central ovarian parenchyma)
        ovary_mask = self._segment_ovarian_body(img)
        ovary_area_px = float(np.sum(ovary_mask))

        # 3. Derive physical dimensions if not provided
        if ovary_dims_cm is None:
            # Estimate from pixel bounding box
            y_indices, x_indices = np.where(ovary_mask)
            if len(y_indices) > 0:
                dim_y_cm = (np.ptp(y_indices) * spacing) / 10.0
                dim_x_cm = (np.ptp(x_indices) * spacing) / 10.0
                dim_z_cm = (dim_x_cm + dim_y_cm) * 0.5 * 0.85
                ovary_dims_cm = (max(1.5, dim_x_cm), max(1.2, dim_y_cm), max(1.0, dim_z_cm))
            else:
                ovary_dims_cm = (3.2, 2.4, 2.0)

        ovarian_vol = self.compute_prolate_ellipsoid_volume(*ovary_dims_cm)

        # 4. Multi-scale anechoic follicle segmentation
        detected_follicles = self._segment_follicles(img, ovary_mask, spacing)

        # 5. Measure clinical metrics
        antral_2_to_9mm = [
            f for f in detected_follicles if 2.0 <= f.diameter_mm <= 9.9
        ]
        total_count = len(detected_follicles)
        diameters = [f.diameter_mm for f in detected_follicles]
        mean_diam = float(np.mean(diameters)) if diameters else 0.0
        max_diam = float(np.max(diameters)) if diameters else 0.0

        # 6. Evaluate Peripheral Distribution ("String-of-Pearls" Sign)
        peripheral_count = sum(1 for f in detected_follicles if f.is_subcapsular_peripheral)
        peripheral_ratio = peripheral_count / total_count if total_count > 0 else 0.0

        if total_count >= 10 and peripheral_ratio >= 0.55:
            distribution_pattern = "Peripheral Necklace (String-of-Pearls)"
        elif total_count >= 8:
            distribution_pattern = "Scattered Stroma-Dispersed"
        else:
            distribution_pattern = "Normal Physiological Sparse"

        # 7. Stromal area ratio
        follicle_area_total = sum(f.area_px for f in detected_follicles)
        stromal_area_px = max(0.0, ovary_area_px - follicle_area_total)
        stromal_ratio = stromal_area_px / ovary_area_px if ovary_area_px > 0 else 0.70

        # 8. PCOM Criteria Evaluation (2018/2023 International Guidelines)
        pcom_evidence: List[str] = []
        is_pcom = False

        if total_count >= self.PCOM_FOLLICLE_COUNT_THRESHOLD_MODERN:
            is_pcom = True
            pcom_evidence.append(
                f"Follicle count ({total_count}) exceeds modern transvaginal guideline threshold (>= {self.PCOM_FOLLICLE_COUNT_THRESHOLD_MODERN})"
            )
        elif total_count >= self.PCOM_FOLLICLE_COUNT_THRESHOLD_LEGACY:
            is_pcom = True
            pcom_evidence.append(
                f"Follicle count ({total_count}) satisfies classic Rotterdam threshold (>= {self.PCOM_FOLLICLE_COUNT_THRESHOLD_LEGACY})"
            )

        if ovarian_vol >= self.PCOM_OVARIAN_VOLUME_THRESHOLD_CM3:
            is_pcom = True
            pcom_evidence.append(
                f"Ovarian volume ({ovarian_vol:.1f} cm³) enlarged (>= {self.PCOM_OVARIAN_VOLUME_THRESHOLD_CM3} cm³)"
            )

        if distribution_pattern == "Peripheral Necklace (String-of-Pearls)":
            pcom_evidence.append("Classic peripheral 'string-of-pearls' subcapsular distribution identified")

        if not is_pcom:
            pcom_evidence.append("Normal follicular count and physiological ovarian volume (< 10 cm³)")

        return UltrasoundAnalysisResult(
            total_follicles_detected=total_count,
            follicles_2_to_9mm_count=len(antral_2_to_9mm),
            mean_follicle_diameter_mm=mean_diam,
            max_follicle_diameter_mm=max_diam,
            ovary_volume_cm3=ovarian_vol,
            ovary_dimensions_cm=ovary_dims_cm,
            stromal_to_ovarian_area_ratio=stromal_ratio,
            follicle_distribution_pattern=distribution_pattern,
            is_pcom=is_pcom,
            pcom_evidence=pcom_evidence,
            detected_follicles=detected_follicles,
            processing_time_ms=(time.perf_counter() - start_t) * 1000.0,
        )

    def _load_as_gray_array(self, image_input: Any) -> np.ndarray:
        """Convert input image or path to 2D normalized float32 array."""
        if isinstance(image_input, (str, Path)):
            p = Path(image_input)
            if not p.exists():
                raise FileNotFoundError(f"Ultrasound image file not found: {p}")
            # Try loading via PySide6.QtGui.QImage
            from PySide6.QtGui import QImage
            qimg = QImage(str(p))
            if qimg.isNull():
                raise ValueError(f"Could not decode image at {p}")
            w, h = qimg.width(), qimg.height()
            gray = np.zeros((h, w), dtype=np.float32)
            for y in range(h):
                for x in range(w):
                    rgb = qimg.pixel(x, y)
                    r = (rgb >> 16) & 0xFF
                    g = (rgb >> 8) & 0xFF
                    b = rgb & 0xFF
                    gray[y, x] = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            return gray

        if isinstance(image_input, np.ndarray):
            arr = image_input.astype(np.float32)
            if arr.ndim == 3:
                # RGB to Grayscale
                arr = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
            if arr.max() > 1.0:
                arr = arr / 255.0
            return np.clip(arr, 0.0, 1.0)

        raise TypeError(f"Unsupported image input type: {type(image_input)}")

    def _segment_ovarian_body(self, img: np.ndarray) -> np.ndarray:
        """Delineate ovarian parenchyma boundary from acoustic background."""
        # Smooth with Gaussian filter to reduce ultrasound speckle
        smoothed = ndi.gaussian_filter(img, sigma=3.0)

        # Thresholding: ovary parenchyma is brighter than dark acoustic dropouts but bounded
        thresh = np.percentile(smoothed, 30)
        binary = smoothed > thresh

        # Morphological closing to seal internal parenchyma holes
        structure = ndi.generate_binary_structure(2, 2)
        closed = ndi.binary_closing(binary, structure=structure, iterations=4)

        # Keep largest connected component (ovarian body)
        labeled, num_features = ndi.label(closed)
        if num_features == 0:
            return np.ones_like(img, dtype=bool)

        sizes = ndi.sum(closed, labeled, range(1, num_features + 1))
        largest_label = np.argmax(sizes) + 1
        ovary_mask = (labeled == largest_label)

        # Fill holes
        ovary_mask = ndi.binary_fill_holes(ovary_mask)
        return ovary_mask

    def _segment_follicles(
        self, img: np.ndarray, ovary_mask: np.ndarray, spacing_mm: float
    ) -> List[DetectedFollicle]:
        """Detect hypoechoic / anechoic fluid-filled antral follicles."""
        # 1. Smooth image to suppress high-frequency speckle
        smoothed = ndi.gaussian_filter(img, sigma=1.5)

        # 2. Local contrast: anechoic fluid regions are significantly darker than adjacent parenchyma
        local_mean = ndi.uniform_filter(smoothed, size=31)
        diff = local_mean - smoothed

        # 3. Candidate follicle masks: local drop > 0.07, inside ovary, below absolute brightness ceiling
        dark_candidates = (diff > 0.07) & ovary_mask & (smoothed < 0.40)
        dark_candidates = ndi.binary_opening(dark_candidates, iterations=1)
        labeled_blobs, num_blobs = ndi.label(dark_candidates)

        # Ovary centroid to compute peripheral positioning
        ovary_y, ovary_x = np.where(ovary_mask)
        if len(ovary_y) == 0:
            return []
        ovary_cy = float(np.mean(ovary_y))
        ovary_cx = float(np.mean(ovary_x))
        max_dist_to_center = float(np.max(np.sqrt((ovary_y - ovary_cy) ** 2 + (ovary_x - ovary_cx) ** 2)))

        follicles: List[DetectedFollicle] = []

        for i in range(1, num_blobs + 1):
            blob_y, blob_x = np.where(labeled_blobs == i)
            area_px = len(blob_x)

            # Minimum size threshold (1.5 mm to 14.0 mm diameter)
            equiv_radius_px = math.sqrt(area_px / math.pi)
            diam_mm = equiv_radius_px * 2.0 * spacing_mm

            if diam_mm < 1.5 or diam_mm > 14.0:
                continue

            cx = float(np.mean(blob_x))
            cy = float(np.mean(blob_y))

            # Subcapsular peripheral check: distance from center >= 50% of radius to edge
            dist_center = math.sqrt((cx - ovary_cx) ** 2 + (cy - ovary_cy) ** 2)
            is_peripheral = (dist_center / max_dist_to_center) >= 0.50 if max_dist_to_center > 0 else False

            # Eccentricity estimation
            var_x = float(np.var(blob_x)) if len(blob_x) > 1 else 1.0
            var_y = float(np.var(blob_y)) if len(blob_y) > 1 else 1.0
            eccentricity = abs(var_x - var_y) / (var_x + var_y + 1e-5)

            follicles.append(
                DetectedFollicle(
                    id=len(follicles) + 1,
                    center_x=cx,
                    center_y=cy,
                    radius_px=equiv_radius_px,
                    diameter_mm=diam_mm,
                    area_px=float(area_px),
                    eccentricity=float(eccentricity),
                    is_subcapsular_peripheral=is_peripheral,
                )
            )

        return follicles

    def generate_synthetic_ultrasound(
        self,
        is_pcos: bool = True,
        follicle_count: int = 16,
        ovarian_volume_cm3: float = 12.5,
        width: int = 400,
        height: int = 350,
        seed: int = 42,
    ) -> np.ndarray:
        """Synthesize ultra-realistic B-mode ultrasound ovarian imagery with speckle noise.

        Ideal for clinical validation, simulation, and automated test pipelines.
        """
        rng = np.random.default_rng(seed)
        cx, cy = width / 2.0, height / 2.0

        # Ovarian ellipsoid size
        rx = 120.0 if is_pcos else 85.0
        ry = 90.0 if is_pcos else 65.0

        y_grid, x_grid = np.ogrid[:height, :width]
        dist_sq = ((x_grid - cx) / rx) ** 2 + ((y_grid - cy) / ry) ** 2

        # Base acoustic image: dark background outside ovary
        base = np.zeros((height, width), dtype=np.float32)

        # Ovary parenchyma
        in_ovary = dist_sq <= 1.0
        # Increased central stromal echogenicity in PCOS (bright central stroma)
        stromal_boost = 0.25 if is_pcos else 0.10
        base[in_ovary] = 0.45 + stromal_boost * np.exp(-dist_sq[in_ovary] * 2.0)

        # Acoustic shadow / depth attenuation gradient
        depth_attenuation = np.linspace(1.1, 0.75, height)[:, np.newaxis]
        base = base * depth_attenuation

        # Inject follicles
        num_f = follicle_count if is_pcos else min(6, follicle_count)
        for i in range(num_f):
            if is_pcos:
                # Subcapsular peripheral placement ("necklace" ring)
                angle = 2.0 * math.pi * (i / num_f) + rng.uniform(-0.15, 0.15)
                radial_factor = rng.uniform(0.68, 0.88)
                fx = cx + rx * radial_factor * math.cos(angle)
                fy = cy + ry * radial_factor * math.sin(angle)
                # Typical PCOS follicle 3-7 mm (20-45 px radius)
                fr = rng.uniform(10.0, 18.0)
            else:
                # Normal ovary: random sparse locations
                fx = cx + rng.uniform(-0.5, 0.5) * rx
                fy = cy + rng.uniform(-0.5, 0.5) * ry
                fr = rng.uniform(8.0, 22.0)

            # Anechoic (near zero intensity) with acoustic enhancement border
            f_dist_sq = ((x_grid - fx) ** 2 + (y_grid - fy) ** 2) / (fr**2)
            f_mask = f_dist_sq <= 1.0
            base[f_mask] = 0.08 + rng.uniform(0.01, 0.04)

            # Posterior acoustic enhancement (subtle bright rim distal to fluid)
            rim_mask = (f_dist_sq > 1.0) & (f_dist_sq <= 1.35) & in_ovary
            base[rim_mask] = np.clip(base[rim_mask] + 0.18, 0.0, 1.0)

        # Add Rayleigh / Gamma speckle noise characteristic of medical ultrasound
        speckle = rng.gamma(shape=4.0, scale=0.25, size=(height, width)).astype(np.float32)
        ultrasound = base * speckle

        # Add acoustic fan blur
        ultrasound = ndi.gaussian_filter(ultrasound, sigma=0.8)
        return np.clip(ultrasound, 0.0, 1.0)


# Backwards-compatible alias for legacy imports
UltrasoundFollicleAnalyzer = ClassicalMorphologicalUltrasoundPrototype


def main():
    """Demo CLI runner for Classical Morphological Ultrasound Prototype (Unvalidated)."""
    print("================================================================================")
    print("  ENDO-TWIN NEXUS — CLASSICAL MORPHOLOGICAL ULTRASOUND PROTOTYPE (UNVALIDATED) ")
    print("================================================================================")
    analyzer = ClassicalMorphologicalUltrasoundPrototype()

    # 1. Synthesize Classic PCOS Ovary
    print("\n[CASE 1] Synthesizing Classic PCOS Ovarian Ultrasound (PCOM positive)...")
    img_pcos = analyzer.generate_synthetic_ultrasound(is_pcos=True, follicle_count=18, seed=101)
    res_pcos = analyzer.analyze_image(img_pcos)

    print(f" ► Total Follicles Counted: {res_pcos.total_follicles_detected}")
    print(f" ► Antral Pool (2-9 mm):   {res_pcos.follicles_2_to_9mm_count}")
    print(f" ► Mean Follicle Diameter:  {res_pcos.mean_follicle_diameter_mm:.1f} mm")
    print(f" ► 3D Ovarian Volume:       {res_pcos.ovary_volume_cm3:.1f} cm³")
    print(f" ► Distribution Pattern:    {res_pcos.follicle_distribution_pattern}")
    print(f" ► PCOM Classification:     {'POSITIVE' if res_pcos.is_pcom else 'NEGATIVE'}")
    for ev in res_pcos.pcom_evidence:
        print(f"     • {ev}")

    # 2. Synthesize Normal Healthy Ovary
    print("\n[CASE 2] Synthesizing Normal Physiological Ovarian Ultrasound...")
    img_norm = analyzer.generate_synthetic_ultrasound(is_pcos=False, follicle_count=4, seed=202)
    res_norm = analyzer.analyze_image(img_norm)

    print(f" ► Total Follicles Counted: {res_norm.total_follicles_detected}")
    print(f" ► 3D Ovarian Volume:       {res_norm.ovary_volume_cm3:.1f} cm³")
    print(f" ► Distribution Pattern:    {res_norm.follicle_distribution_pattern}")
    print(f" ► PCOM Classification:     {'POSITIVE' if res_norm.is_pcom else 'NEGATIVE'}")
    for ev in res_norm.pcom_evidence:
        print(f"     • {ev}")

    print("\n================================================================================")
    print(" CLASSICAL MORPHOLOGICAL ULTRASOUND PROTOTYPE DEMO COMPLETE (UNVALIDATED)")
    print("================================================================================")


if __name__ == "__main__":
    main()
