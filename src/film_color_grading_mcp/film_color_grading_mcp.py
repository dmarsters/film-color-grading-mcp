"""
Film Color Grading MCP Server

Three-layer architecture for zero-cost color grading aesthetic composition:
- Layer 1: Pure taxonomy (film stocks, LUT families, grading styles, color science)
- Layer 2: Deterministic mapping (intent → parameters, lift/gamma/gain, vocabulary)
- Layer 3: Claude synthesis interface

Phase 2.6: Rhythmic presets with 5 curated oscillation patterns
    - warmth_shift (16):        bleach_bypass ↔ golden_hour (cool ↔ warm)
    - saturation_pulse (22):    desaturated_noir ↔ technicolor (drain ↔ flood)
    - contrast_breathing (18):  log_flat ↔ bleach_bypass (flat ↔ crushed)
    - complementary_drift (24): teal_orange ↔ pastel_portra (split ↔ unified)
    - mood_cycle (30):          day_for_night ↔ golden_hour (cold ↔ warm, LCM hub)

Phase 2.7: Attractor visualization prompt generation
    - 7 discovered/curated attractor presets from Tier 4D analysis
    - Composite, split-view, and sequence prompt modes
    - Domain registry helper for emergent attractor discovery

Decomposition: Inverse pipeline (text description → 5D coordinates)
    - decompose_grading_from_description: keyword matching against visual types
    - validate_grading_decomposition_round_trip: self-test fidelity check
    - Layer 2 deterministic (0 LLM tokens)

Complements Stage Lighting MCP: lighting defines where light comes from
and how hard it is; color grading defines what the light *feels like*
after it hits the sensor. Together they complete the full
illumination-to-sensor pipeline.

Based on professional DI (Digital Intermediate) workflows, ASC CDL,
ACES color science, and established film stock characteristics.
"""

from fastmcp import FastMCP
import json
import math
from typing import Dict, List, Any, Optional

mcp = FastMCP("Film Color Grading")


# ============================================================================
# LAYER 1: COLOR GRADING TAXONOMY (0 TOKENS)
# ============================================================================

# Grading style taxonomy — established looks from cinema history
GRADING_STYLES = {
    "teal_orange": {
        "name": "Teal & Orange",
        "description": "Dominant complementary split: cool blue-green shadows against warm amber-orange skin/highlights. The defining blockbuster look of the 2000s–2020s.",
        "era": "2000s–present",
        "reference_films": ["Transformers", "Mad Max: Fury Road", "John Wick"],
        "mood": "energetic, commercial, high-impact",
        "technical_basis": "Complementary color theory — skin tones (orange) pop against teal shadows",
        "lift_gamma_gain": {
            "lift": {"r": -0.08, "g": 0.02, "b": 0.06},
            "gamma": {"r": 0.00, "g": -0.02, "b": 0.00},
            "gain": {"r": 0.06, "g": 0.02, "b": -0.06}
        },
        "characteristics": [
            "shadow-side pushed toward teal/cyan",
            "skin tones protected and warmed to peach-amber",
            "highlight roll-off into warm orange-gold",
            "midtone separation between warm and cool zones",
            "strong color contrast creating visual pop"
        ]
    },
    "bleach_bypass": {
        "name": "Bleach Bypass",
        "description": "Desaturated, high-contrast, silver-retention look. Originally a photochemical process of skipping the bleach step in film development.",
        "era": "1990s–2000s",
        "reference_films": ["Saving Private Ryan", "Minority Report", "Se7en"],
        "mood": "gritty, documentary-feel, intense, unsettling",
        "technical_basis": "Silver retention increases contrast and reduces saturation simultaneously",
        "lift_gamma_gain": {
            "lift": {"r": 0.02, "g": 0.02, "b": 0.02},
            "gamma": {"r": -0.02, "g": -0.02, "b": -0.02},
            "gain": {"r": -0.04, "g": -0.04, "b": -0.04}
        },
        "characteristics": [
            "dramatically reduced saturation — near-monochrome but with color memory",
            "crushed black levels with silver-metallic shadow quality",
            "high midtone contrast creating gritty textural emphasis",
            "skin tones drained to pale olive-grey",
            "highlight blooming with halated edges"
        ]
    },
    "technicolor": {
        "name": "Technicolor / Saturated Classic",
        "description": "Vivid, hyper-saturated colour with deep blacks and luminous highlights. The three-strip Technicolor aesthetic of Golden Age Hollywood.",
        "era": "1930s–1960s, revived digitally",
        "reference_films": ["The Wizard of Oz", "Singin' in the Rain", "La La Land"],
        "mood": "magical, nostalgic, romantic, theatrical",
        "technical_basis": "Three-strip dye-transfer process produced saturated primaries with characteristic dye curves",
        "lift_gamma_gain": {
            "lift": {"r": -0.02, "g": -0.02, "b": -0.02},
            "gamma": {"r": 0.04, "g": 0.02, "b": 0.00},
            "gain": {"r": 0.06, "g": 0.04, "b": 0.02}
        },
        "characteristics": [
            "deeply saturated primary colours — reds, blues, greens all vivid",
            "rich black levels with no milkiness",
            "luminous creamy skin tones with warm bias",
            "slightly exaggerated colour separation between adjacent hues",
            "characteristic magenta-red bias in warm tones"
        ]
    },
    "desaturated_noir": {
        "name": "Desaturated Noir",
        "description": "Near-monochrome with selective color survival. Not true black-and-white but deeply drained, letting occasional color bleed through shadow.",
        "era": "classic noir through neo-noir",
        "reference_films": ["Sin City (partial)", "The Man Who Wasn't There", "Ida"],
        "mood": "brooding, pessimistic, morally ambiguous, elegant",
        "technical_basis": "Extreme desaturation with luminance-weighted contrast curves",
        "lift_gamma_gain": {
            "lift": {"r": -0.01, "g": 0.00, "b": 0.02},
            "gamma": {"r": -0.01, "g": -0.01, "b": 0.00},
            "gain": {"r": 0.00, "g": -0.02, "b": -0.02}
        },
        "characteristics": [
            "saturation drained to 10-20% — colour ghosts rather than colour",
            "deep crushed blacks with hard shadow edges",
            "high contrast ratio emphasizing chiaroscuro light patterns",
            "cool blue-steel cast in shadows",
            "occasional warm colour surviving in highlights (cigarette ember, lipstick)"
        ]
    },
    "golden_hour": {
        "name": "Golden Hour / Magic Hour",
        "description": "Warm amber-gold overall cast simulating the quality of light in the hour before sunset. Rich, romantic, nostalgic warmth.",
        "era": "perennial — Malick, Lubezki, natural-light cinema",
        "reference_films": ["Days of Heaven", "The Thin Red Line", "Nomadland"],
        "mood": "nostalgic, romantic, contemplative, bittersweet",
        "technical_basis": "Low colour temperature (3200-3800K equivalent) with lifted shadows retaining warmth",
        "lift_gamma_gain": {
            "lift": {"r": 0.04, "g": 0.02, "b": -0.02},
            "gamma": {"r": 0.03, "g": 0.01, "b": -0.02},
            "gain": {"r": 0.06, "g": 0.04, "b": -0.04}
        },
        "characteristics": [
            "overall amber-gold warmth pervading all tonal ranges",
            "soft lifted shadows with warm orange undertone",
            "skin tones glowing with internal luminosity",
            "highlights rolling off into honey-gold",
            "gentle contrast preserving shadow detail"
        ]
    },
    "day_for_night": {
        "name": "Day for Night / Moonlit",
        "description": "Cool blue cast simulating moonlight or night exterior. Deep shadows, restricted highlight range, blue-silver tonality.",
        "era": "classic through modern",
        "reference_films": ["Collateral", "Drive", "Moonlight"],
        "mood": "nocturnal, isolated, urban, contemplative, dangerous",
        "technical_basis": "Heavy blue push in shadows and midtones, underexposure, crushed highlights",
        "lift_gamma_gain": {
            "lift": {"r": -0.06, "g": -0.02, "b": 0.08},
            "gamma": {"r": -0.03, "g": -0.01, "b": 0.04},
            "gain": {"r": -0.04, "g": 0.00, "b": 0.02}
        },
        "characteristics": [
            "dominant blue-steel cast in shadows and midtones",
            "severely restricted highlight range — nothing truly white",
            "skin tones cooled to pale blue-grey",
            "deep underexposed shadow zones with lost detail",
            "practical light sources (streetlamps, signs) providing only warm accent"
        ]
    },
    "cross_processed": {
        "name": "Cross-Processed",
        "description": "Shifted hues from processing film in wrong chemistry. Greens push toward yellow, blues toward cyan, unpredictable colour shifts.",
        "era": "1990s fashion/music video aesthetic",
        "reference_films": ["Wong Kar-wai films", "Trainspotting", "90s music videos"],
        "mood": "edgy, fashion-forward, artificial, disorienting",
        "technical_basis": "E-6 slide film in C-41 chemistry (or vice versa) creates characteristic curve crossover",
        "lift_gamma_gain": {
            "lift": {"r": -0.04, "g": 0.06, "b": -0.02},
            "gamma": {"r": 0.02, "g": 0.04, "b": -0.04},
            "gain": {"r": 0.04, "g": -0.02, "b": 0.06}
        },
        "characteristics": [
            "unpredictable hue shifts — greens pushing yellow, blues pushing cyan",
            "elevated contrast with crushed toe and shoulder",
            "strong colour cast varying across tonal range",
            "skin tones shifted to unnatural green-yellow or magenta",
            "characteristic colour crossover in midtones"
        ]
    },
    "pastel_portra": {
        "name": "Pastel / Portra",
        "description": "Soft, lifted shadows, gentle saturation, film-emulation warmth. The Kodak Portra 400/800 aesthetic — flattering, airy, approachable.",
        "era": "2010s–present (film revival aesthetic)",
        "reference_films": ["Lady Bird", "Moonrise Kingdom", "indie/A24 aesthetic"],
        "mood": "gentle, intimate, youthful, optimistic, indie",
        "technical_basis": "Lifted toe (shadows never reach true black), gentle S-curve, warm mid bias",
        "lift_gamma_gain": {
            "lift": {"r": 0.06, "g": 0.04, "b": 0.03},
            "gamma": {"r": 0.02, "g": 0.01, "b": 0.00},
            "gain": {"r": 0.02, "g": 0.01, "b": -0.01}
        },
        "characteristics": [
            "lifted shadows — blacks never reach true zero, milky-soft toe",
            "gentle pastel saturation — present but never aggressive",
            "warm skin-tone bias with flattering peach undertone",
            "soft highlight roll-off with retained detail",
            "slight overall warmth without heavy colour cast"
        ]
    },
    "log_flat": {
        "name": "LOG / Flat",
        "description": "Ungraded logarithmic exposure with maximum dynamic range preserved. The raw canvas before creative grading — deliberately neutral.",
        "era": "digital cinema (ARRI LogC, RED Log3G10, Sony S-Log)",
        "reference_films": ["raw dailies", "VFX plates", "documentary capture"],
        "mood": "neutral, clinical, maximum-information, pre-creative",
        "technical_basis": "Logarithmic encoding maps sensor DR to display-legal range, preserving shadow and highlight detail",
        "lift_gamma_gain": {
            "lift": {"r": 0.00, "g": 0.00, "b": 0.00},
            "gamma": {"r": 0.00, "g": 0.00, "b": 0.00},
            "gain": {"r": 0.00, "g": 0.00, "b": 0.00}
        },
        "characteristics": [
            "flat, low-contrast appearance with full shadow and highlight detail",
            "no creative colour bias — neutral grey balance",
            "wide dynamic range preserved at expense of immediate visual punch",
            "milky shadows that feel unfinished and clinical",
            "skin tones appear washed-out and grey without grading"
        ]
    },
    "orange_teal_inverted": {
        "name": "Inverted Split / Cold Highlights",
        "description": "Reverse complementary: warm amber shadows against cool blue highlights. Creates an unusual atmospheric tension.",
        "era": "art-house, experimental",
        "reference_films": ["Under the Skin", "Blade Runner 2049 (sections)", "Ex Machina"],
        "mood": "alien, atmospheric, tension, controlled unease",
        "technical_basis": "Inverse of teal-orange — warm lift, cool gain",
        "lift_gamma_gain": {
            "lift": {"r": 0.06, "g": 0.02, "b": -0.04},
            "gamma": {"r": 0.00, "g": 0.00, "b": 0.00},
            "gain": {"r": -0.06, "g": -0.02, "b": 0.06}
        },
        "characteristics": [
            "warm amber-orange glow in shadow regions",
            "cool blue-steel highlights creating atmospheric chill",
            "midtones caught in transition between warm and cool",
            "skin tones reading differently in shadow vs highlight",
            "unusual perceptual tension from inverted expectations"
        ]
    },
    "film_print": {
        "name": "Film Print / Projection",
        "description": "The look of projected film print — slightly faded, with characteristic dye curves, gate weave, and print-through density.",
        "era": "pre-digital projection era",
        "reference_films": ["any pre-2005 theatrical print", "The Master (shot 65mm)"],
        "mood": "cinematic, authentic, tactile, analogue warmth",
        "technical_basis": "Print stock dye density curves (Kodak Vision, Fuji Eterna intermediates)",
        "lift_gamma_gain": {
            "lift": {"r": 0.02, "g": 0.01, "b": -0.01},
            "gamma": {"r": 0.01, "g": 0.00, "b": -0.01},
            "gain": {"r": 0.03, "g": 0.02, "b": -0.02}
        },
        "characteristics": [
            "slightly lifted black point from print-through density",
            "gentle warm bias from dye-coupler ageing",
            "soft highlight shoulder with graceful roll-off",
            "fine grain texture visible in midtones",
            "characteristic dye-curve colour separation in saturated zones"
        ]
    },
}


# Film stock emulation characteristics
FILM_STOCKS = {
    "kodak_5219": {
        "name": "Kodak Vision3 500T (5219)",
        "type": "tungsten_negative",
        "iso": 500,
        "color_temp": 3200,
        "characteristics": "warm shadow bias, beautiful skin tones, moderate grain, wide latitude",
        "saturation": "moderate-warm",
        "grain": "medium-fine",
        "use_case": "most-used motion picture negative — the default cinema stock"
    },
    "kodak_5207": {
        "name": "Kodak Vision3 250D (5207)",
        "type": "daylight_negative",
        "iso": 250,
        "color_temp": 5500,
        "characteristics": "clean daylight balance, fine grain, neutral colour, excellent highlight latitude",
        "saturation": "neutral-clean",
        "grain": "fine",
        "use_case": "daylight exteriors, landscape, bright conditions"
    },
    "fuji_eterna_vivid": {
        "name": "Fujifilm Eterna Vivid 500",
        "type": "tungsten_negative",
        "iso": 500,
        "color_temp": 3200,
        "characteristics": "slightly cooler than Kodak, sharper grain structure, vivid but controlled colour",
        "saturation": "vivid-cool",
        "grain": "medium-structured",
        "use_case": "Asian cinema, cooler palette preference"
    },
    "kodak_portra_400": {
        "name": "Kodak Portra 400",
        "type": "daylight_still",
        "iso": 400,
        "color_temp": 5500,
        "characteristics": "exceptional skin tones, pastel-soft saturation, lifted shadows, warm bias",
        "saturation": "soft-pastel",
        "grain": "fine-smooth",
        "use_case": "portrait, fashion, indie film emulation, the 'film look'"
    },
    "kodak_ektar_100": {
        "name": "Kodak Ektar 100",
        "type": "daylight_still",
        "iso": 100,
        "color_temp": 5500,
        "characteristics": "ultra-fine grain, vivid saturated colour, punchy contrast, deep blacks",
        "saturation": "vivid-punchy",
        "grain": "ultra-fine",
        "use_case": "landscape, product, vivid colour work"
    },
    "ilford_hp5": {
        "name": "Ilford HP5 Plus 400",
        "type": "bw_still",
        "iso": 400,
        "color_temp": None,
        "characteristics": "classic B&W grain, wide tonal range, push-processable, gritty at high ISO",
        "saturation": "none (B&W)",
        "grain": "medium-characterful",
        "use_case": "documentary B&W, street photography, reportage"
    },
    "kodachrome_64": {
        "name": "Kodachrome 64",
        "type": "daylight_slide",
        "iso": 64,
        "color_temp": 5500,
        "characteristics": "legendary colour rendering — warm reds, rich blues, archival stability, unique dye set",
        "saturation": "rich-warm",
        "grain": "ultra-fine",
        "use_case": "travel, documentary, the iconic 'Kodachrome look'"
    },
    "cinestill_800t": {
        "name": "CineStill 800T",
        "type": "tungsten_still",
        "iso": 800,
        "color_temp": 3200,
        "characteristics": "halation glow around highlights (removed remjet), neon-friendly, night aesthetic",
        "saturation": "moderate-neon",
        "grain": "medium-large",
        "use_case": "night photography, neon signs, urban nightlife, halation effect"
    }
}


# ASC CDL (American Society of Cinematographers Color Decision List) reference
ASC_CDL_REFERENCE = {
    "description": "Industry-standard color correction parameters",
    "parameters": {
        "slope": "Multiplier applied to each channel (gain). Range: 0.0-2.0, neutral: 1.0",
        "offset": "Value added to each channel (lift). Range: -1.0 to 1.0, neutral: 0.0",
        "power": "Exponent applied to each channel (gamma). Range: 0.1-3.0, neutral: 1.0",
        "saturation": "Global saturation multiplier. Range: 0.0-2.0, neutral: 1.0"
    },
    "formula": "out = (in × slope + offset) ^ power",
    "note": "Three-channel (RGB) operation applied per-pixel"
}


# Color harmony modes
COLOR_HARMONY_MODES = {
    "monochromatic": {
        "description": "Single hue with tonal variation only",
        "shadow_hue_offset": 0,
        "highlight_hue_offset": 0,
        "visual_effect": "unified mood, tonal depth without colour conflict"
    },
    "analogous": {
        "description": "Adjacent hues — warm-to-warm or cool-to-cool",
        "shadow_hue_offset": 30,
        "highlight_hue_offset": -30,
        "visual_effect": "harmonious colour flow, natural temperature gradient"
    },
    "complementary_split": {
        "description": "Opposite hues — warm shadows/cool highlights or vice versa",
        "shadow_hue_offset": 180,
        "highlight_hue_offset": 0,
        "visual_effect": "maximum colour contrast, visual pop, commercial energy"
    },
    "triadic": {
        "description": "Three evenly spaced hues — complex colour palette",
        "shadow_hue_offset": 120,
        "highlight_hue_offset": -120,
        "visual_effect": "rich complex palette, requires careful balance"
    },
    "split_complementary": {
        "description": "Base hue plus two hues adjacent to its complement",
        "shadow_hue_offset": 150,
        "highlight_hue_offset": -150,
        "visual_effect": "softer than pure complementary, more nuanced tension"
    }
}


# Contrast curve types
CONTRAST_CURVES = {
    "linear": {
        "description": "No contrast modification — 1:1 input to output",
        "toe_compression": 0.0,
        "shoulder_rolloff": 0.0,
        "midtone_contrast": 0.0,
        "visual_effect": "flat, clinical, maximum information preservation"
    },
    "gentle_s": {
        "description": "Subtle S-curve — slight shadow deepen, slight highlight compression",
        "toe_compression": 0.15,
        "shoulder_rolloff": 0.15,
        "midtone_contrast": 0.20,
        "visual_effect": "pleasing standard contrast, film-like roll-off"
    },
    "strong_s": {
        "description": "Aggressive S-curve — crushed shadows, compressed highlights",
        "toe_compression": 0.40,
        "shoulder_rolloff": 0.35,
        "midtone_contrast": 0.50,
        "visual_effect": "punchy, dramatic, lost shadow/highlight detail"
    },
    "lifted_blacks": {
        "description": "Raised black point — shadows never reach true zero",
        "toe_compression": -0.20,
        "shoulder_rolloff": 0.10,
        "midtone_contrast": 0.10,
        "visual_effect": "milky, faded, film-print quality, soft nostalgic"
    },
    "crushed": {
        "description": "Hard black crush — shadows slammed to zero aggressively",
        "toe_compression": 0.60,
        "shoulder_rolloff": 0.20,
        "midtone_contrast": 0.40,
        "visual_effect": "graphic, high-contrast, noir, lost shadow detail"
    },
    "highlight_bloom": {
        "description": "Extended highlight rolloff with halation-like softness",
        "toe_compression": 0.10,
        "shoulder_rolloff": 0.50,
        "midtone_contrast": 0.15,
        "visual_effect": "dreamy highlights, soft overexposure, romantic"
    }
}


# ============================================================================
# Phase 2.6/2.7 Parameter Space Definition
# ============================================================================
#
# 5D normalized morphospace for the full range of color grading aesthetics.
#
# This is the SENSOR-SIDE complement to stage-lighting-mcp's SOURCE-SIDE
# parameters. Together they form the complete illumination pipeline:
#   Stage Lighting → [Scene] → Film Color Grading → [Final Image]

GRADING_PARAMETER_NAMES = [
    "shadow_warmth",     # 0 = cool blue shadows → 1 = warm amber shadows
    "highlight_warmth",  # 0 = cool blue highlights → 1 = warm gold highlights
    "saturation_level",  # 0 = monochrome/desaturated → 1 = hyper-vivid
    "contrast_curve",    # 0 = flat/log → 1 = crushed/extreme contrast
    "color_split",       # 0 = monochromatic (uniform) → 1 = max complementary split
]

GRADING_PARAMETER_BOUNDS = [0.0, 1.0]
GRADING_DIMENSIONALITY = 5


# ============================================================================
# 10 Canonical Grading States
# ============================================================================

GRADING_CANONICAL_STATES: Dict[str, Dict[str, float]] = {
    "teal_orange": {
        "shadow_warmth": 0.15,
        "highlight_warmth": 0.85,
        "saturation_level": 0.65,
        "contrast_curve": 0.55,
        "color_split": 0.90,
    },
    "bleach_bypass": {
        "shadow_warmth": 0.40,
        "highlight_warmth": 0.45,
        "saturation_level": 0.15,
        "contrast_curve": 0.80,
        "color_split": 0.10,
    },
    "technicolor": {
        "shadow_warmth": 0.55,
        "highlight_warmth": 0.65,
        "saturation_level": 0.90,
        "contrast_curve": 0.60,
        "color_split": 0.35,
    },
    "desaturated_noir": {
        "shadow_warmth": 0.30,
        "highlight_warmth": 0.35,
        "saturation_level": 0.08,
        "contrast_curve": 0.85,
        "color_split": 0.15,
    },
    "golden_hour": {
        "shadow_warmth": 0.80,
        "highlight_warmth": 0.90,
        "saturation_level": 0.55,
        "contrast_curve": 0.35,
        "color_split": 0.20,
    },
    "day_for_night": {
        "shadow_warmth": 0.10,
        "highlight_warmth": 0.20,
        "saturation_level": 0.30,
        "contrast_curve": 0.70,
        "color_split": 0.30,
    },
    "cross_processed": {
        "shadow_warmth": 0.35,
        "highlight_warmth": 0.60,
        "saturation_level": 0.70,
        "contrast_curve": 0.65,
        "color_split": 0.75,
    },
    "pastel_portra": {
        "shadow_warmth": 0.60,
        "highlight_warmth": 0.55,
        "saturation_level": 0.40,
        "contrast_curve": 0.25,
        "color_split": 0.15,
    },
    "log_flat": {
        "shadow_warmth": 0.50,
        "highlight_warmth": 0.50,
        "saturation_level": 0.35,
        "contrast_curve": 0.05,
        "color_split": 0.00,
    },
    "film_print": {
        "shadow_warmth": 0.55,
        "highlight_warmth": 0.60,
        "saturation_level": 0.50,
        "contrast_curve": 0.45,
        "color_split": 0.20,
    },
}


# ============================================================================
# 6 Visual Types (nearest-neighbor vocabulary targets)
# ============================================================================

GRADING_VISUAL_TYPES = {
    "warm_immersive": {
        "center": {
            "shadow_warmth": 0.75, "highlight_warmth": 0.80,
            "saturation_level": 0.55, "contrast_curve": 0.35,
            "color_split": 0.20,
        },
        "keywords": [
            "amber-gold warmth pervading all tonal zones",
            "honey-toned highlights rolling off with soft luminosity",
            "shadows retaining warm orange undertone",
            "skin glowing with internal radiance",
            "gentle contrast preserving shadow detail in warm envelope",
        ],
        "optical": {"finish": "warm_satin", "scatter": "soft_halation", "transparency": "luminous_warm"},
        "color_associations": ["amber gold", "honey", "warm peach", "sunset orange", "antique cream"],
    },
    "cold_clinical": {
        "center": {
            "shadow_warmth": 0.15, "highlight_warmth": 0.25,
            "saturation_level": 0.30, "contrast_curve": 0.65,
            "color_split": 0.25,
        },
        "keywords": [
            "cool blue-steel tonality across shadow and midtone range",
            "restricted warm colours — skin reading pale and exposed",
            "high contrast with deep black crush and limited highlight",
            "nocturnal or institutional atmosphere from colour temperature",
            "desaturated palette with occasional warm accent punctuation",
        ],
        "optical": {"finish": "cool_matte", "scatter": "sharp_minimal", "transparency": "dense_opaque"},
        "color_associations": ["steel blue", "slate grey", "cold cyan", "midnight", "clinical white"],
    },
    "complementary_pop": {
        "center": {
            "shadow_warmth": 0.20, "highlight_warmth": 0.80,
            "saturation_level": 0.65, "contrast_curve": 0.55,
            "color_split": 0.85,
        },
        "keywords": [
            "strong complementary colour split between shadow and highlight",
            "teal-cyan shadow zone against amber-orange highlight zone",
            "midtone transition band where warm and cool hues cross",
            "saturated colour contrast creating commercial visual energy",
            "skin tones protected as warm island in cool surrounding field",
        ],
        "optical": {"finish": "glossy_vivid", "scatter": "moderate_bloom", "transparency": "saturated_translucent"},
        "color_associations": ["teal-cyan shadow", "amber-orange highlight", "complementary pair", "neon accent"],
    },
    "faded_nostalgic": {
        "center": {
            "shadow_warmth": 0.58, "highlight_warmth": 0.55,
            "saturation_level": 0.38, "contrast_curve": 0.22,
            "color_split": 0.12,
        },
        "keywords": [
            "lifted black point — shadows never reaching true zero",
            "gentle pastel saturation softening all colour relationships",
            "milky faded quality evoking projected film print",
            "warm bias without aggressive colour cast",
            "soft highlight roll-off with grain-like textural quality",
        ],
        "optical": {"finish": "matte_soft", "scatter": "diffuse_grain", "transparency": "milky_lifted"},
        "color_associations": ["faded cream", "pastel peach", "soft lavender", "muted sage", "warm grey"],
    },
    "vivid_theatrical": {
        "center": {
            "shadow_warmth": 0.50, "highlight_warmth": 0.60,
            "saturation_level": 0.85, "contrast_curve": 0.60,
            "color_split": 0.40,
        },
        "keywords": [
            "deeply saturated primary colours with maximum chroma",
            "rich black levels supporting vivid colour field",
            "Technicolor-intensity dye saturation in all hue families",
            "luminous highlight peaks carrying saturated colour information",
            "theatrical colour presence demanding visual attention",
        ],
        "optical": {"finish": "rich_gloss", "scatter": "dye_transfer", "transparency": "deep_saturated"},
        "color_associations": ["vivid red", "deep blue", "emerald green", "golden yellow", "rich magenta"],
    },
    "gritty_desaturated": {
        "center": {
            "shadow_warmth": 0.38, "highlight_warmth": 0.40,
            "saturation_level": 0.12, "contrast_curve": 0.82,
            "color_split": 0.10,
        },
        "keywords": [
            "colour drained to near-monochrome ghost palette",
            "high contrast emphasizing texture over colour",
            "metallic silver quality in midtone and shadow zones",
            "gritty documentary feel from saturation removal",
            "rare surviving colour bleeding through desaturation",
        ],
        "optical": {"finish": "silver_gelatin", "scatter": "grain_heavy", "transparency": "dense_matte"},
        "color_associations": ["charcoal", "silver", "warm grey", "bone white", "faint olive"],
    },
}


# ============================================================================
# Visual Vocabulary (parameter-indexed descriptors for prompt generation)
# ============================================================================

GRADING_VISUAL_VOCABULARY = {
    "shadow_character": [
        "neutral grey shadows with no colour cast",
        "slight cool blue hint in deepest shadow zones",
        "noticeable blue-steel shadow colour temperature",
        "balanced shadow tone between warm and cool",
        "faint warm undertone in shadow base",
        "distinct amber-warm shadow colouring",
        "rich orange-warm shadow zones glowing from within",
        "deep saturated warm amber pervading all shadow areas",
    ],
    "highlight_character": [
        "cool white highlights with blue-steel peak",
        "slightly cool highlight roll-off toward blue",
        "neutral clean highlight with no colour bias",
        "faint warm tint in brightest highlights",
        "noticeable golden warmth in highlight peaks",
        "rich amber-gold highlight roll-off",
        "honey-toned luminous highlights",
        "deep saturated warm gold pervading all highlight zones",
    ],
    "saturation_quality": [
        "fully monochrome — all colour information removed",
        "near-monochrome with faint colour ghost surviving",
        "deeply desaturated — colour present but whispered",
        "restrained natural saturation — present but not dominant",
        "moderate pleasing saturation — film-standard colour",
        "elevated vivid colour — saturated primaries asserting themselves",
        "rich hyper-saturated colour field demanding attention",
        "maximum chroma explosion — Technicolor-intensity saturation",
    ],
    "contrast_quality": [
        "flat LOG — no contrast curve applied, maximum DR preserved",
        "lifted soft — raised black point, gentle tone mapping",
        "gentle S-curve — pleasing standard film contrast",
        "moderate punch — defined shadows, compressed highlights",
        "strong contrast — deep blacks, bright highlights, midtone snap",
        "high contrast — crushed shadows, lost highlight detail",
        "extreme contrast — graphic separation, lost tonal subtlety",
        "brutal crush — pure black, pure white, minimal midtone",
    ],
    "color_relationship": [
        "monochromatic — single hue family throughout all tones",
        "near-monochromatic — unified palette with subtle variation",
        "analogous — adjacent hues creating harmonious flow",
        "gentle split — mild warm/cool differentiation between zones",
        "moderate split — clear warm highlight/cool shadow distinction",
        "strong complementary — pronounced warm/cool opposition",
        "maximum split — full complementary contrast between tonal zones",
        "complex triadic — three-way hue interaction across tonal range",
    ],
    "texture_grain": [
        "clean digital — no visible grain or noise structure",
        "minimal grain — barely perceptible fine structure",
        "light film grain — subtle organic texture in midtones",
        "moderate grain — characteristic film stock texture present",
        "pronounced grain — visible structure adding tactile quality",
        "heavy grain — dominant textural element affecting sharpness",
        "coarse grain — large clumps creating impressionistic quality",
        "extreme grain — grain as primary visual characteristic",
    ],
    "emotional_register": [
        "clinical neutral — no emotional colour direction",
        "cool detachment — observational, distanced, institutional",
        "gentle melancholy — subdued, contemplative, bittersweet",
        "balanced warmth — comfortable, approachable, inviting",
        "romantic glow — nostalgic, warm, emotionally present",
        "energetic pop — commercial, exciting, visually assertive",
        "theatrical drama — heightened, operatic, emotionally intense",
        "overwhelming — all colour pushed to maximum impact",
    ],
}


# ============================================================================
# Phase 2.6 Rhythmic Presets
# ============================================================================
#
# Periods chosen for productive interactions with other domains:
#   16: Shared gap-filler with patina (unique pair)
#   18: Shared with nuclear, catastrophe, diatom, splash, patina
#   22: Shared with catastrophe, heraldic, splash
#   24: Shared with patina, near catastrophe/diatom
#   30: Major LCM hub — full-system synchronization

GRADING_RHYTHMIC_PRESETS = {
    "warmth_shift": {
        "period": 16,
        "state_a": "bleach_bypass",
        "state_b": "golden_hour",
        "pattern": "sinusoidal",
        "description": (
            "Cool desaturated grit warming into golden amber glow — "
            "the emotional temperature dial from alienation to intimacy. "
            "Unique period 16 shared with patina for paired temporal transitions."
        ),
    },
    "saturation_pulse": {
        "period": 22,
        "state_a": "desaturated_noir",
        "state_b": "technicolor",
        "pattern": "sinusoidal",
        "description": (
            "Monochrome noir draining into vivid Technicolor saturation — "
            "the full dynamic range of colour presence. "
            "Syncs with catastrophe/heraldic/splash period 22."
        ),
    },
    "contrast_breathing": {
        "period": 18,
        "state_a": "log_flat",
        "state_b": "bleach_bypass",
        "pattern": "triangular",
        "description": (
            "Flat LOG latitude crushing into bleach-bypass grit — "
            "the contrast curve oscillation from maximum information to "
            "maximum graphic impact. Shared period 18 with nuclear/splash/patina."
        ),
    },
    "complementary_drift": {
        "period": 24,
        "state_a": "teal_orange",
        "state_b": "pastel_portra",
        "pattern": "sinusoidal",
        "description": (
            "Hard complementary split softening into unified pastel harmony — "
            "from commercial energy to intimate gentleness. "
            "Period 24 shared with patina for cross-domain colour-age pairing."
        ),
    },
    "mood_cycle": {
        "period": 30,
        "state_a": "day_for_night",
        "state_b": "golden_hour",
        "pattern": "sinusoidal",
        "description": (
            "Cold blue moonlight warming into golden sunset — "
            "the full diurnal emotional arc from isolation to connection. "
            "MAJOR LCM HUB period 30 for full-system synchronization."
        ),
    },
}


# ============================================================================
# Phase 2.7 Attractor Presets
# ============================================================================

GRADING_ATTRACTOR_PRESETS = {
    # ── Tier 1: Stable Cores ──────────────────────────────────────────
    "period_30": {
        "name": "Period 30 — Universal Sync",
        "description": (
            "Dominant LCM synchronization. Grading mood_cycle preset "
            "(period 30) locks directly into this attractor. Grade sits "
            "in the warm-immersive territory — golden-hour warmth with "
            "moderate saturation and gentle contrast. The most stable "
            "multi-domain grading state, evoking natural-light cinema."
        ),
        "basin_size": 0.116,
        "classification": "lcm_sync",
        "source_domains": ["microscopy", "diatom", "heraldic", "surface_design", "splash", "patina", "grading"],
        "state": {
            "shadow_warmth": 0.60,
            "highlight_warmth": 0.65,
            "saturation_level": 0.48,
            "contrast_curve": 0.38,
            "color_split": 0.22,
        },
    },
    "period_29": {
        "name": "Period 29 — Emergent Resonance",
        "description": (
            "Purely emergent multi-domain attractor. Grade character is a "
            "film-print warmth with moderate contrast — between golden_hour "
            "and pastel_portra, with the gentle authority of projected film. "
            "This grading state exists nowhere in any single canonical style."
        ),
        "basin_size": 0.084,
        "classification": "lcm_sync",
        "source_domains": ["microscopy", "nuclear", "catastrophe", "diatom", "heraldic"],
        "state": {
            "shadow_warmth": 0.55,
            "highlight_warmth": 0.58,
            "saturation_level": 0.45,
            "contrast_curve": 0.42,
            "color_split": 0.18,
        },
    },
    "period_19": {
        "name": "Period 19 — Gap Flow",
        "description": (
            "Novel gap-filler between periods 18 and 20. "
            "Grade is a precise cross-processed edge state — the moment "
            "where colour shifts are present but haven't become dominant, "
            "creating subtle perceptual unease. Prime-period irrational beats."
        ),
        "basin_size": 0.074,
        "classification": "novel",
        "source_domains": ["microscopy", "nuclear", "catastrophe", "diatom"],
        "state": {
            "shadow_warmth": 0.40,
            "highlight_warmth": 0.55,
            "saturation_level": 0.52,
            "contrast_curve": 0.50,
            "color_split": 0.45,
        },
    },
    # ── Tier 2: Specialized ───────────────────────────────────────────
    "period_28": {
        "name": "Period 28 — Composite Beat",
        "description": (
            "Novel composite beat. Grade sits in tension between "
            "bleach-bypass desaturation and vivid colour — the moment "
            "where residual colour breaks through metallic grey like "
            "blood through bandages. Held breath between styles."
        ),
        "basin_size": 0.024,
        "classification": "novel",
        "source_domains": ["microscopy", "nuclear", "catastrophe", "diatom"],
        "state": {
            "shadow_warmth": 0.38,
            "highlight_warmth": 0.48,
            "saturation_level": 0.28,
            "contrast_curve": 0.68,
            "color_split": 0.30,
        },
    },
    "period_60": {
        "name": "Period 60 — Harmonic Hub",
        "description": (
            "Major LCM hub. Grade oscillates through full style repertoire — "
            "every canonical grading look gets a moment in the long cycle. "
            "Complex synchronization for advanced multi-domain composition."
        ),
        "basin_size": 0.040,
        "classification": "harmonic",
        "source_domains": ["microscopy", "nuclear", "catastrophe", "diatom"],
        "state": {
            "shadow_warmth": 0.48,
            "highlight_warmth": 0.52,
            "saturation_level": 0.45,
            "contrast_curve": 0.48,
            "color_split": 0.30,
        },
    },
    # ── Tier 3: Curated Edge States ───────────────────────────────────
    "bifurcation_edge": {
        "name": "Bifurcation Edge — Style Threshold",
        "description": (
            "Curated state at the exact boundary between warm and cool "
            "grading identity. Neither golden hour nor day-for-night — "
            "the white-balance tipping point where emotional temperature "
            "could fall either way. Maximum narrative ambiguity."
        ),
        "basin_size": None,
        "classification": "curated",
        "source_domains": ["grading"],
        "state": {
            "shadow_warmth": 0.48,
            "highlight_warmth": 0.52,
            "saturation_level": 0.42,
            "contrast_curve": 0.50,
            "color_split": 0.35,
        },
    },
    "organic_complexity": {
        "name": "Organic Complexity — Projected Film",
        "description": (
            "Curated state at maximum organic film-like complexity. "
            "The look of a well-graded film print projected in a "
            "darkened theatre — warm, textured, alive with grain and "
            "dye-curve character. The platonic ideal of 'cinematic'."
        ),
        "basin_size": None,
        "classification": "curated",
        "source_domains": ["grading"],
        "state": {
            "shadow_warmth": 0.55,
            "highlight_warmth": 0.62,
            "saturation_level": 0.52,
            "contrast_curve": 0.45,
            "color_split": 0.22,
        },
    },
}


# ============================================================================
# Phase 2.6/2.7 Helper Functions
# ============================================================================

def _grading_euclidean_distance(a: Dict[str, float], b: Dict[str, float]) -> float:
    return math.sqrt(sum((a[p] - b[p]) ** 2 for p in GRADING_PARAMETER_NAMES))


def _grading_nearest_canonical(state: Dict[str, float]) -> tuple:
    best_id, best_dist = None, float("inf")
    for sid, coords in GRADING_CANONICAL_STATES.items():
        d = _grading_euclidean_distance(state, coords)
        if d < best_dist:
            best_id, best_dist = sid, d
    return best_id, best_dist


def _grading_nearest_visual_type(state: Dict[str, float]) -> tuple:
    best_id, best_dist = None, float("inf")
    for vid, vdata in GRADING_VISUAL_TYPES.items():
        d = _grading_euclidean_distance(state, vdata["center"])
        if d < best_dist:
            best_id, best_dist = vid, d
    return best_id, best_dist


def _grading_interpolate_states(
    state_a: Dict[str, float], state_b: Dict[str, float],
    t: float, pattern: str = "sinusoidal",
) -> Dict[str, float]:
    if pattern == "sinusoidal":
        alpha = 0.5 * (1.0 - math.cos(math.pi * t))
    elif pattern == "triangular":
        alpha = 2.0 * t if t <= 0.5 else 2.0 * (1.0 - t)
    elif pattern == "square":
        alpha = 0.0 if t < 0.5 else 1.0
    else:
        alpha = t
    return {p: state_a[p] + alpha * (state_b[p] - state_a[p]) for p in GRADING_PARAMETER_NAMES}


def _grading_select_vocabulary(state: Dict[str, float]) -> Dict[str, List[str]]:
    selected = {}
    for category, terms in GRADING_VISUAL_VOCABULARY.items():
        if category == "shadow_character":
            idx = round(state["shadow_warmth"] * (len(terms) - 1))
        elif category == "highlight_character":
            idx = round(state["highlight_warmth"] * (len(terms) - 1))
        elif category == "saturation_quality":
            idx = round(state["saturation_level"] * (len(terms) - 1))
        elif category == "contrast_quality":
            idx = round(state["contrast_curve"] * (len(terms) - 1))
        elif category == "color_relationship":
            idx = round(state["color_split"] * (len(terms) - 1))
        elif category == "texture_grain":
            # Infer grain from contrast and saturation
            v = (state["contrast_curve"] * 0.4 + (1.0 - state["saturation_level"]) * 0.3 + 0.3 * 0.5)
            idx = round(v * (len(terms) - 1))
        elif category == "emotional_register":
            # Complex: warmth + saturation + contrast
            v = (state["shadow_warmth"] * 0.3 + state["highlight_warmth"] * 0.3
                 + state["saturation_level"] * 0.2 + state["contrast_curve"] * 0.2)
            idx = round(v * (len(terms) - 1))
        else:
            idx = 0
        idx = max(0, min(idx, len(terms) - 1))
        neighbors = [terms[max(0, idx - 1)], terms[idx], terms[min(len(terms) - 1, idx + 1)]]
        selected[category] = list(dict.fromkeys(neighbors))
    return selected


def _extract_grading_keywords(text: str) -> Dict[str, List[str]]:
    text_lower = text.lower()
    matches = {"styles": [], "stocks": [], "moods": [], "technical": []}

    style_patterns = {
        "teal_orange": ["teal", "orange", "blockbuster", "complementary"],
        "bleach_bypass": ["bleach", "bypass", "desaturated", "gritty", "saving private ryan"],
        "technicolor": ["technicolor", "saturated", "vivid", "wizard of oz"],
        "desaturated_noir": ["noir", "monochrome", "black and white", "b&w", "desaturated"],
        "golden_hour": ["golden", "warm", "sunset", "magic hour", "amber"],
        "day_for_night": ["night", "moonlit", "blue", "cold", "nocturnal", "drive"],
        "cross_processed": ["cross process", "xpro", "shifted", "fashion", "wong kar"],
        "pastel_portra": ["pastel", "portra", "soft", "indie", "lifted", "film look", "a24"],
        "log_flat": ["log", "flat", "raw", "ungraded", "arri", "red"],
        "film_print": ["film print", "projected", "analogue", "celluloid", "print"],
    }
    for style, patterns in style_patterns.items():
        for p in patterns:
            if p in text_lower:
                matches["styles"].append(style)
                break

    mood_patterns = {
        "romantic": ["romantic", "love", "intimate", "tender"],
        "gritty": ["gritty", "raw", "documentary", "realistic"],
        "dreamy": ["dreamy", "ethereal", "soft", "hazy"],
        "tense": ["tense", "thriller", "suspense", "horror"],
        "nostalgic": ["nostalgic", "vintage", "retro", "memory", "old"],
        "epic": ["epic", "grand", "sweeping", "cinematic"],
    }
    for mood, patterns in mood_patterns.items():
        for p in patterns:
            if p in text_lower:
                matches["moods"].append(mood)
                break

    return matches


# ============================================================================
# Decomposition Helpers (Layer 2 — deterministic, 0 tokens)
# ============================================================================
# Inverse of the generative pipeline: text description → 5D coordinates.
# Completes the round-trip: coordinates → prompt → image → description → coords.
# Algorithm from decompose_design.py — keyword matching against GRADING_VISUAL_TYPES.

_GRADING_DECOMPOSE_STOP_WORDS = frozenset({
    'a', 'an', 'the', 'in', 'on', 'at', 'to', 'of', 'for', 'with',
    'by', 'from', 'and', 'or', 'but', 'as', 'is', 'are', 'was', 'were',
    'be', 'been', 'being', 'has', 'have', 'had', 'do', 'does', 'did',
    'no', 'not', 'all', 'its', 'this', 'that', 'into', 'over',
})

# Tuning constants
_DECOMPOSE_SUBSTRING_WEIGHT = 1.0   # Full fragment found in text
_DECOMPOSE_WORD_OVERLAP_WEIGHT = 0.3  # Individual word from fragment
_DECOMPOSE_OPTICAL_WEIGHT = 0.5     # Optical property value found
_DECOMPOSE_COLOR_WEIGHT = 0.4       # Color association found
_DECOMPOSE_SOFTMAX_TEMP = 1.5       # Higher = more uniform blending
_DECOMPOSE_MIN_CONFIDENCE = 0.05    # Below this → domain not detected


def _decompose_extract_fragments(keyword: str) -> List[str]:
    """Extract matchable sub-phrases from a keyword string.

    Sliding window of 2-4 words over the keyword, plus the full keyword.
    Skips fragments that are mostly stop words.
    """
    words = keyword.lower().split()
    fragments = []
    if len(words) >= 3:
        fragments.append(keyword.lower())
    for window_size in [4, 3, 2]:
        for i in range(len(words) - window_size + 1):
            window = words[i:i + window_size]
            frag = ' '.join(window)
            content_words = [w for w in window
                             if len(w) > 3 and w not in _GRADING_DECOMPOSE_STOP_WORDS]
            if len(content_words) >= 1:
                fragments.append(frag)
    return fragments


def _decompose_score_visual_type(
    vtype_data: Dict[str, Any],
    word_set: set,
    full_text: str,
) -> tuple:
    """Score a single visual type against tokenized input text.

    Returns (score, matched_fragments_list).
    """
    import re as _re
    score = 0.0
    matched = []

    # --- Keyword fragment matching ---
    for keyword in vtype_data.get("keywords", []):
        fragments = _decompose_extract_fragments(keyword)
        best_frag_score = 0.0
        best_frag = None
        for frag in fragments:
            if frag in full_text:
                if _DECOMPOSE_SUBSTRING_WEIGHT > best_frag_score:
                    best_frag_score = _DECOMPOSE_SUBSTRING_WEIGHT
                    best_frag = frag
            else:
                frag_words = set(frag.split()) - _GRADING_DECOMPOSE_STOP_WORDS
                if frag_words:
                    overlap = len(frag_words & word_set) / len(frag_words)
                    word_score = overlap * _DECOMPOSE_WORD_OVERLAP_WEIGHT
                    if word_score > best_frag_score:
                        best_frag_score = word_score
                        best_frag = frag
        if best_frag and best_frag_score > 0:
            score += best_frag_score
            matched.append(best_frag)

    # --- Optical property matching ---
    optical = vtype_data.get("optical", {})
    for prop_name, prop_value in optical.items():
        prop_words = set(prop_value.lower().replace('_', ' ').split())
        prop_overlap = len(prop_words & word_set)
        if prop_overlap > 0:
            score += _DECOMPOSE_OPTICAL_WEIGHT * (prop_overlap / len(prop_words))
            matched.append(f"optical:{prop_value}")

    # --- Color association matching ---
    for color in vtype_data.get("color_associations", []):
        color_lower = color.lower()
        if color_lower in full_text:
            score += _DECOMPOSE_COLOR_WEIGHT
            matched.append(f"color:{color}")
        else:
            color_words = set(color_lower.split()) - _GRADING_DECOMPOSE_STOP_WORDS
            if color_words:
                overlap = len(color_words & word_set)
                if overlap > 0:
                    score += _DECOMPOSE_COLOR_WEIGHT * 0.5 * (overlap / len(color_words))

    return score, matched


def _decompose_softmax(scores: Dict[str, float]) -> Dict[str, float]:
    """Softmax with temperature over type scores."""
    if not scores or max(scores.values()) == 0:
        n = len(scores)
        return {k: 1.0 / n for k in scores} if n > 0 else {}
    t = _DECOMPOSE_SOFTMAX_TEMP
    max_s = max(scores.values())
    exps = {k: math.exp((v - max_s) / t) for k, v in scores.items()}
    total = sum(exps.values())
    return {k: v / total for k, v in exps.items()}


def _decompose_blend_coordinates(weights: Dict[str, float]) -> Dict[str, float]:
    """Weighted average of visual type centers."""
    result = {p: 0.0 for p in GRADING_PARAMETER_NAMES}
    for vid, vdata in GRADING_VISUAL_TYPES.items():
        w = weights.get(vid, 0)
        if w > 0:
            for p in GRADING_PARAMETER_NAMES:
                result[p] += w * vdata["center"].get(p, 0)
    return result


def _decompose_grading(description: str) -> Dict[str, Any]:
    """Core decomposition: text description → 5D grading coordinates.

    Layer 2: deterministic, 0 LLM tokens.

    Algorithm:
      1. Tokenize description into word set + lowered full text
      2. Score each GRADING_VISUAL_TYPES entry by keyword/optical/color match
      3. Softmax scores → blend weights
      4. Weighted-average visual type centers → 5D coordinates
      5. Confidence = max_score / max_possible_score

    Returns dict with coordinates, confidence, nearest_type, and metadata.
    """
    import re as _re

    # 1. Tokenize
    lower = description.lower()
    word_set = set(_re.findall(r'[a-z]+(?:-[a-z]+)*', lower))

    # 2. Score each visual type
    type_scores = {}
    all_matched = []
    optical_matches = {}

    for vid, vdata in GRADING_VISUAL_TYPES.items():
        score, matched = _decompose_score_visual_type(vdata, word_set, lower)
        type_scores[vid] = score
        all_matched.extend(matched)
        for m in matched:
            if m.startswith("optical:"):
                val = m.split(":", 1)[1]
                for pn, pv in vdata.get("optical", {}).items():
                    if pv == val:
                        optical_matches[pn] = val

    color_matches = [m.split(":", 1)[1] for m in all_matched if m.startswith("color:")]

    # 3. Confidence
    max_score = max(type_scores.values()) if type_scores else 0
    # Max possible: 5 keywords × 1.0 + 3 optical × 0.5 + 5 colors × 0.4
    max_possible = (5 * _DECOMPOSE_SUBSTRING_WEIGHT
                    + 3 * _DECOMPOSE_OPTICAL_WEIGHT
                    + 5 * _DECOMPOSE_COLOR_WEIGHT)
    confidence = min(1.0, max_score / max_possible) if max_possible > 0 else 0.0

    if confidence < _DECOMPOSE_MIN_CONFIDENCE:
        return {
            "domain_id": "film_color_grading",
            "coordinates": {p: 0.5 for p in GRADING_PARAMETER_NAMES},
            "confidence": 0.0,
            "nearest_type": "",
            "nearest_type_distance": None,
            "type_scores": {k: round(v, 3) for k, v in type_scores.items()},
            "type_weights": {},
            "matched_fragments": [],
            "optical_match": {},
            "color_matches": [],
            "detected": False,
        }

    # 4. Blend coordinates
    weights = _decompose_softmax(type_scores)
    coordinates = _decompose_blend_coordinates(weights)

    # 5. Nearest type
    nearest_type = max(type_scores, key=type_scores.get)
    nearest_center = GRADING_VISUAL_TYPES[nearest_type]["center"]
    nearest_distance = _grading_euclidean_distance(coordinates, nearest_center)

    unique_matched = list(dict.fromkeys(
        m for m in all_matched if not m.startswith(("optical:", "color:"))
    ))

    return {
        "domain_id": "film_color_grading",
        "coordinates": {k: round(v, 4) for k, v in coordinates.items()},
        "confidence": round(confidence, 4),
        "nearest_type": nearest_type,
        "nearest_type_distance": round(nearest_distance, 4),
        "type_scores": {k: round(v, 3) for k, v in type_scores.items()},
        "type_weights": {k: round(v, 4) for k, v in weights.items()},
        "matched_fragments": unique_matched,
        "optical_match": optical_matches,
        "color_matches": color_matches,
        "detected": True,
    }


# ============================================================================
# LAYER 1: Pure Taxonomy Tools (0 tokens)
# ============================================================================

@mcp.tool()
def list_grading_styles() -> str:
    """
    List all 11 grading styles with mood, era, and technical basis.

    LAYER 1: Pure taxonomy enumeration (0 LLM tokens).

    Returns overview including: Teal & Orange, Bleach Bypass, Technicolor,
    Desaturated Noir, Golden Hour, Day for Night, Cross-Processed,
    Pastel/Portra, LOG/Flat, Inverted Split, Film Print.
    """
    result = {}
    for sid, sdata in GRADING_STYLES.items():
        result[sid] = {
            "name": sdata["name"],
            "description": sdata["description"],
            "era": sdata["era"],
            "mood": sdata["mood"],
        }
    return json.dumps({"grading_styles": result, "total_styles": len(result)}, indent=2)


@mcp.tool()
def get_grading_style_details(style_id: str) -> str:
    """
    Get complete specification for a grading style including lift/gamma/gain.

    LAYER 1: Pure taxonomy retrieval (0 LLM tokens).

    Args:
        style_id: One of: teal_orange, bleach_bypass, technicolor,
                  desaturated_noir, golden_hour, day_for_night,
                  cross_processed, pastel_portra, log_flat,
                  orange_teal_inverted, film_print
    """
    if style_id not in GRADING_STYLES:
        return json.dumps({"error": f"Unknown: {style_id}", "available": list(GRADING_STYLES.keys())})
    return json.dumps(GRADING_STYLES[style_id], indent=2)


@mcp.tool()
def list_film_stocks() -> str:
    """
    List all 8 film stock emulations with characteristics.

    LAYER 1: Pure taxonomy enumeration (0 LLM tokens).

    Stocks: Kodak 5219 (500T), Kodak 5207 (250D), Fuji Eterna Vivid,
    Kodak Portra 400, Kodak Ektar 100, Ilford HP5, Kodachrome 64,
    CineStill 800T.
    """
    result = {}
    for fid, fdata in FILM_STOCKS.items():
        result[fid] = {
            "name": fdata["name"],
            "type": fdata["type"],
            "iso": fdata["iso"],
            "characteristics": fdata["characteristics"],
            "use_case": fdata["use_case"],
        }
    return json.dumps({"film_stocks": result, "total_stocks": len(result)}, indent=2)


@mcp.tool()
def get_film_stock_details(stock_id: str) -> str:
    """Get complete specification for a film stock. Layer 1 (0 tokens)."""
    if stock_id not in FILM_STOCKS:
        return json.dumps({"error": f"Unknown: {stock_id}", "available": list(FILM_STOCKS.keys())})
    return json.dumps(FILM_STOCKS[stock_id], indent=2)


@mcp.tool()
def list_contrast_curves() -> str:
    """List all 6 contrast curve types with visual effects. Layer 1 (0 tokens)."""
    return json.dumps({"contrast_curves": CONTRAST_CURVES, "total_curves": len(CONTRAST_CURVES)}, indent=2)


@mcp.tool()
def list_color_harmony_modes() -> str:
    """List all 5 color harmony modes with visual effects. Layer 1 (0 tokens)."""
    return json.dumps({"harmony_modes": COLOR_HARMONY_MODES, "total_modes": len(COLOR_HARMONY_MODES)}, indent=2)


@mcp.tool()
def get_asc_cdl_reference() -> str:
    """Get ASC CDL (Color Decision List) parameter reference. Layer 1 (0 tokens)."""
    return json.dumps(ASC_CDL_REFERENCE, indent=2)


# ============================================================================
# LAYER 2: Deterministic Mapping Tools (0 tokens)
# ============================================================================

@mcp.tool()
def classify_grading_intent(user_intent: str) -> str:
    """
    Classify color grading intent from user description.

    LAYER 2: Deterministic keyword matching (0 LLM tokens).

    Args:
        user_intent: Description of desired grading aesthetic
    """
    matches = _extract_grading_keywords(user_intent)

    primary_style = matches["styles"][0] if matches["styles"] else "film_print"
    moods = matches["moods"] if matches["moods"] else ["cinematic"]

    # Map mood to style if no direct style match
    if not matches["styles"]:
        mood_to_style = {
            "romantic": "golden_hour", "gritty": "bleach_bypass",
            "dreamy": "pastel_portra", "tense": "desaturated_noir",
            "nostalgic": "film_print", "epic": "technicolor",
        }
        for m in moods:
            if m in mood_to_style:
                primary_style = mood_to_style[m]
                break

    style_data = GRADING_STYLES[primary_style]
    total_matches = sum(len(v) for v in matches.values())
    confidence = min(total_matches / 4.0, 1.0)

    return json.dumps({
        "primary_style": primary_style,
        "style_details": {
            "name": style_data["name"],
            "mood": style_data["mood"],
            "era": style_data["era"],
        },
        "detected_moods": moods,
        "confidence": round(max(confidence, 0.3), 2),
        "matched_keywords": matches,
        "lift_gamma_gain": style_data["lift_gamma_gain"],
    }, indent=2)


@mcp.tool()
def map_grading_parameters(
    style_id: str,
    intensity: str = "moderate",
    emphasis: str = "balanced",
    film_stock: Optional[str] = None,
) -> str:
    """
    Map grading style to complete visual parameters.

    Layer 2: Deterministic operation (0 tokens).

    Args:
        style_id: Grading style ID
        intensity: subtle, moderate, or dramatic
        emphasis: shadow, highlight, saturation, contrast, or balanced
        film_stock: Optional film stock to emulate
    """
    if style_id not in GRADING_STYLES:
        return json.dumps({"error": f"Unknown: {style_id}", "available": list(GRADING_STYLES.keys())})

    style = GRADING_STYLES[style_id]
    state = GRADING_CANONICAL_STATES.get(style_id, GRADING_CANONICAL_STATES["film_print"])

    vtype, vdist = _grading_nearest_visual_type(state)
    vdata = GRADING_VISUAL_TYPES[vtype]
    vocab = _grading_select_vocabulary(state)

    intensity_weights = {"subtle": 0.6, "moderate": 1.0, "dramatic": 1.5}
    weight = intensity_weights.get(intensity, 1.0)

    # Determine contrast curve type
    cc = state["contrast_curve"]
    if cc < 0.15:
        curve_type = "linear"
    elif cc < 0.30:
        curve_type = "lifted_blacks"
    elif cc < 0.50:
        curve_type = "gentle_s"
    elif cc < 0.70:
        curve_type = "strong_s"
    elif cc < 0.85:
        curve_type = "crushed"
    else:
        curve_type = "crushed"

    # Determine harmony mode
    cs = state["color_split"]
    if cs < 0.15:
        harmony = "monochromatic"
    elif cs < 0.35:
        harmony = "analogous"
    elif cs < 0.60:
        harmony = "split_complementary"
    elif cs < 0.80:
        harmony = "complementary_split"
    else:
        harmony = "complementary_split"

    result = {
        "style_id": style_id,
        "style_name": style["name"],
        "intensity": intensity,
        "emphasis": emphasis,
        "weight": weight,
        "state": state,
        "nearest_visual_type": vtype,
        "visual_distance": round(vdist, 4),
        "lift_gamma_gain": style["lift_gamma_gain"],
        "contrast_curve_type": curve_type,
        "contrast_curve_details": CONTRAST_CURVES[curve_type],
        "color_harmony": harmony,
        "color_harmony_details": COLOR_HARMONY_MODES[harmony],
        "characteristics": style["characteristics"],
        "optical_properties": vdata["optical"],
        "keywords": vdata["keywords"],
        "color_associations": vdata["color_associations"],
        "full_vocabulary": vocab,
    }

    if film_stock and film_stock in FILM_STOCKS:
        result["film_stock"] = FILM_STOCKS[film_stock]

    return json.dumps(result, indent=2)


# ============================================================================
# LAYER 3: Claude Synthesis Interface
# ============================================================================

@mcp.tool()
def enhance_grading_prompt(
    user_intent: str,
    style_override: Optional[str] = None,
    film_stock: Optional[str] = None,
    intensity: str = "moderate",
) -> str:
    """
    Prepare complete color grading enhancement for Claude synthesis.

    LAYER 3 INTERFACE: Combines Layer 1 & 2 into structured data
    ready for Claude to synthesize into an enhanced image prompt.

    Args:
        user_intent: Description of desired grading aesthetic
        style_override: Optional specific style (auto-detected if not provided)
        film_stock: Optional film stock to emulate
        intensity: Enhancement intensity (subtle, moderate, dramatic)
    """
    classification = json.loads(classify_grading_intent(user_intent))
    style_id = style_override or classification["primary_style"]

    params = json.loads(map_grading_parameters(
        style_id=style_id, intensity=intensity, film_stock=film_stock,
    ))

    return json.dumps({
        "original_intent": user_intent,
        "intensity": intensity,
        "classification": classification,
        "grading_specification": params,
        "synthesis_instructions": {
            "task": "Synthesize image generation prompt from color grading parameters",
            "approach": "Translate DI colour science into concrete visual descriptors",
            "emphasis": f"Apply {intensity} intensity to vocabulary selection",
            "guidelines": [
                "Use lift_gamma_gain values for precise shadow/mid/highlight colour direction",
                "Reference contrast_curve_type for tonal handling vocabulary",
                "Translate color_harmony into visible warm/cool zone description",
                "Name the specific colour temperatures and colour casts",
                "Describe what the grade does to skin tones specifically",
                "Reference the emotional register for mood vocabulary",
            ],
        },
    }, indent=2)


# ============================================================================
# PHASE 2.6: Rhythmic Composition Tools (0 tokens)
# ============================================================================

@mcp.tool()
def get_grading_canonical_states() -> str:
    """List all 10 canonical grading states with 5D coordinates. Layer 1 (0 tokens)."""
    result = {}
    for sid, coords in GRADING_CANONICAL_STATES.items():
        vtype, vdist = _grading_nearest_visual_type(coords)
        result[sid] = {"coordinates": coords, "nearest_visual_type": vtype, "visual_distance": round(vdist, 4)}
    return json.dumps({
        "canonical_states": result, "parameter_names": GRADING_PARAMETER_NAMES,
        "dimensionality": GRADING_DIMENSIONALITY, "total_states": len(result),
    }, indent=2)


@mcp.tool()
def get_grading_visual_types() -> str:
    """List all 6 grading visual types with keywords and optical properties. Layer 1 (0 tokens)."""
    result = {}
    for vid, vdata in GRADING_VISUAL_TYPES.items():
        result[vid] = {"center": vdata["center"], "keywords": vdata["keywords"],
                       "optical": vdata["optical"], "color_associations": vdata["color_associations"]}
    return json.dumps({"visual_types": result, "total_types": len(result),
                       "parameter_names": GRADING_PARAMETER_NAMES}, indent=2)


@mcp.tool()
def list_grading_rhythmic_presets() -> str:
    """
    List all 5 Phase 2.6 rhythmic presets for color grading.

    Available presets:
        warmth_shift (16):        bleach_bypass ↔ golden_hour
        saturation_pulse (22):    desaturated_noir ↔ technicolor
        contrast_breathing (18):  log_flat ↔ bleach_bypass
        complementary_drift (24): teal_orange ↔ pastel_portra
        mood_cycle (30):          day_for_night ↔ golden_hour
    """
    result = {}
    for name, cfg in GRADING_RHYTHMIC_PRESETS.items():
        result[name] = {"period": cfg["period"], "state_a": cfg["state_a"],
                        "state_b": cfg["state_b"], "pattern": cfg["pattern"],
                        "description": cfg["description"]}
    return json.dumps({"presets": result, "total_presets": len(result),
                       "periods": sorted(set(c["period"] for c in GRADING_RHYTHMIC_PRESETS.values()))}, indent=2)


@mcp.tool()
def apply_grading_rhythmic_preset(preset_name: str) -> str:
    """Apply a curated grading rhythmic pattern preset. Layer 2 (0 tokens)."""
    if preset_name not in GRADING_RHYTHMIC_PRESETS:
        return json.dumps({"error": f"Unknown: {preset_name}", "available": list(GRADING_RHYTHMIC_PRESETS.keys())})
    cfg = GRADING_RHYTHMIC_PRESETS[preset_name]
    state_a = GRADING_CANONICAL_STATES[cfg["state_a"]]
    state_b = GRADING_CANONICAL_STATES[cfg["state_b"]]
    period = cfg["period"]
    sequence = []
    for step in range(period):
        t = step / period
        state = _grading_interpolate_states(state_a, state_b, t, cfg["pattern"])
        vtype, vdist = _grading_nearest_visual_type(state)
        sequence.append({"step": step, "phase": round(t, 4),
                         "state": {k: round(v, 4) for k, v in state.items()},
                         "nearest_visual_type": vtype, "visual_distance": round(vdist, 4)})
    return json.dumps({"preset": preset_name, "period": period, "pattern": cfg["pattern"],
                       "state_a": cfg["state_a"], "state_b": cfg["state_b"],
                       "description": cfg["description"], "sequence": sequence,
                       "total_steps": len(sequence)}, indent=2)


@mcp.tool()
def generate_grading_rhythmic_sequence(
    state_a_id: str, state_b_id: str, oscillation_pattern: str = "sinusoidal",
    num_cycles: int = 3, steps_per_cycle: int = 20, phase_offset: float = 0.0,
) -> str:
    """Generate custom rhythmic oscillation between any two grading states. Layer 2 (0 tokens)."""
    if state_a_id not in GRADING_CANONICAL_STATES:
        return json.dumps({"error": f"Unknown: {state_a_id}", "available": list(GRADING_CANONICAL_STATES.keys())})
    if state_b_id not in GRADING_CANONICAL_STATES:
        return json.dumps({"error": f"Unknown: {state_b_id}", "available": list(GRADING_CANONICAL_STATES.keys())})
    state_a = GRADING_CANONICAL_STATES[state_a_id]
    state_b = GRADING_CANONICAL_STATES[state_b_id]
    total_steps = num_cycles * steps_per_cycle
    sequence = []
    for step in range(total_steps):
        raw_t = step / steps_per_cycle + phase_offset
        t = raw_t % 1.0
        state = _grading_interpolate_states(state_a, state_b, t, oscillation_pattern)
        vtype, vdist = _grading_nearest_visual_type(state)
        sequence.append({"step": step, "cycle": step // steps_per_cycle, "phase": round(t, 4),
                         "state": {k: round(v, 4) for k, v in state.items()},
                         "nearest_visual_type": vtype, "visual_distance": round(vdist, 4)})
    return json.dumps({"state_a": state_a_id, "state_b": state_b_id, "pattern": oscillation_pattern,
                       "num_cycles": num_cycles, "steps_per_cycle": steps_per_cycle,
                       "phase_offset": phase_offset, "total_steps": total_steps, "sequence": sequence}, indent=2)


@mcp.tool()
def compute_grading_distance(grading_id_1: str, grading_id_2: str) -> str:
    """Compute distance between two grading states in 5D parameter space. Layer 2 (0 tokens)."""
    if grading_id_1 not in GRADING_CANONICAL_STATES:
        return json.dumps({"error": f"Unknown: {grading_id_1}", "available": list(GRADING_CANONICAL_STATES.keys())})
    if grading_id_2 not in GRADING_CANONICAL_STATES:
        return json.dumps({"error": f"Unknown: {grading_id_2}", "available": list(GRADING_CANONICAL_STATES.keys())})
    a = GRADING_CANONICAL_STATES[grading_id_1]
    b = GRADING_CANONICAL_STATES[grading_id_2]
    diffs = {p: round(b[p] - a[p], 4) for p in GRADING_PARAMETER_NAMES}
    dist = _grading_euclidean_distance(a, b)
    return json.dumps({"grading_id_1": grading_id_1, "grading_id_2": grading_id_2,
                       "euclidean_distance": round(dist, 4), "per_parameter_diff": diffs,
                       "dominant_axis": max(diffs, key=lambda p: abs(diffs[p]))}, indent=2)


@mcp.tool()
def compute_grading_trajectory(start_id: str, end_id: str, num_steps: int = 20) -> str:
    """Compute smooth trajectory between two grading states. Layer 2 (0 tokens)."""
    if start_id not in GRADING_CANONICAL_STATES:
        return json.dumps({"error": f"Unknown: {start_id}", "available": list(GRADING_CANONICAL_STATES.keys())})
    if end_id not in GRADING_CANONICAL_STATES:
        return json.dumps({"error": f"Unknown: {end_id}", "available": list(GRADING_CANONICAL_STATES.keys())})
    a = GRADING_CANONICAL_STATES[start_id]
    b = GRADING_CANONICAL_STATES[end_id]
    total_dist = _grading_euclidean_distance(a, b)
    trajectory = []
    for i in range(num_steps + 1):
        t = i / num_steps
        state = {p: round(a[p] + t * (b[p] - a[p]), 4) for p in GRADING_PARAMETER_NAMES}
        vtype, vdist = _grading_nearest_visual_type(state)
        nearest_canon, cdist = _grading_nearest_canonical(state)
        trajectory.append({"step": i, "t": round(t, 4), "state": state,
                           "nearest_visual_type": vtype, "visual_distance": round(vdist, 4),
                           "nearest_canonical": nearest_canon, "canonical_distance": round(cdist, 4)})
    return json.dumps({"start": start_id, "end": end_id, "total_distance": round(total_dist, 4),
                       "num_steps": num_steps, "trajectory": trajectory}, indent=2)


@mcp.tool()
def extract_grading_visual_vocabulary(
    state: Optional[Dict[str, float]] = None,
    grading_id: Optional[str] = None,
    strength: float = 1.0,
) -> str:
    """Extract visual vocabulary from grading parameter coordinates. Layer 2 (0 tokens)."""
    if state is None and grading_id is None:
        return json.dumps({"error": "Provide either state or grading_id"})
    if grading_id is not None:
        if grading_id not in GRADING_CANONICAL_STATES:
            return json.dumps({"error": f"Unknown: {grading_id}", "available": list(GRADING_CANONICAL_STATES.keys())})
        state = GRADING_CANONICAL_STATES[grading_id]
    for p in GRADING_PARAMETER_NAMES:
        if p not in state:
            return json.dumps({"error": f"Missing parameter: {p}", "required": GRADING_PARAMETER_NAMES})
    vtype, vdist = _grading_nearest_visual_type(state)
    vdata = GRADING_VISUAL_TYPES[vtype]
    vocab = _grading_select_vocabulary(state)
    nearest_canon, cdist = _grading_nearest_canonical(state)
    return json.dumps({
        "nearest_visual_type": vtype, "distance": round(vdist, 4),
        "keywords": vdata["keywords"], "optical_properties": vdata["optical"],
        "color_associations": vdata["color_associations"],
        "nearest_canonical_state": nearest_canon, "canonical_distance": round(cdist, 4),
        "vocabulary_by_category": vocab, "strength": strength,
        "input_state": {k: round(v, 4) for k, v in state.items()},
    }, indent=2)


# ============================================================================
# DECOMPOSITION: Text Description → 5D Coordinates (0 tokens)
# ============================================================================

@mcp.tool()
def decompose_grading_from_description(description: str) -> str:
    """Decompose a text description into 5D grading parameter coordinates.

    LAYER 2: Deterministic keyword matching (0 LLM tokens).

    Inverse of the generative pipeline. Takes an image description
    (from Claude vision output, user text, or any aesthetic description)
    and recovers the film color grading coordinates by matching against
    the 6 GRADING_VISUAL_TYPES keyword/optical/color vocabularies.

    Algorithm:
      1. Tokenize → word set + lowered text
      2. Score each visual type by keyword fragment, optical, and color match
      3. Softmax → blend weights
      4. Weighted-average of visual type centers → 5D coordinates
      5. Confidence = how much grading vocabulary is present

    Confidence is NOT "how good the image is" — it measures how much
    of the film color grading domain's vocabulary is present in the
    description. Low confidence means the description doesn't contain
    grading-specific language, not that the image is bad.

    Args:
        description: Image description text (from Claude vision,
                     user description, or any text describing an
                     aesthetic artifact).

    Returns:
        JSON with coordinates, confidence, nearest visual type,
        matched fragments, and scoring metadata.

    Example:
        >>> decompose_grading_from_description(
        ...     "warm golden hour light with amber shadows, soft contrast, "
        ...     "honey-toned highlights, and gentle pastel saturation"
        ... )
        {
            "coordinates": {"shadow_warmth": 0.68, "highlight_warmth": 0.72, ...},
            "confidence": 0.45,
            "nearest_type": "warm_immersive",
            ...
        }
    """
    result = _decompose_grading(description)
    return json.dumps(result, indent=2)


@mcp.tool()
def validate_grading_decomposition_round_trip() -> str:
    """Test decomposition fidelity by round-tripping through visual types.

    LAYER 2: Deterministic self-test (0 LLM tokens).

    For each visual type, uses its own keywords as the "description",
    decomposes back to coordinates, and measures reconstruction error.
    If the decomposer can't recover coordinates from the keywords
    that DEFINE the type, it can't handle real descriptions either.

    Returns:
        JSON with per-type accuracy, reconstruction error, and
        overall nearest-type classification accuracy.
    """
    results = []

    for vid, vdata in GRADING_VISUAL_TYPES.items():
        # Use the type's own keywords as description
        desc = ". ".join(vdata["keywords"])
        decomp = _decompose_grading(desc)

        # Per-parameter error vs original center
        center = vdata["center"]
        param_errors = {}
        for p in GRADING_PARAMETER_NAMES:
            original = center.get(p, 0)
            recovered = decomp["coordinates"].get(p, 0)
            param_errors[p] = abs(original - recovered)

        reconstruction_error = sum(param_errors.values()) / len(param_errors)

        results.append({
            "type_id": vid,
            "confidence": decomp["confidence"],
            "nearest_type": decomp["nearest_type"],
            "correct_nearest": decomp["nearest_type"] == vid,
            "reconstruction_error": round(reconstruction_error, 4),
            "param_errors": {k: round(v, 4) for k, v in param_errors.items()},
            "matched_count": len(decomp["matched_fragments"]),
        })

    correct_count = sum(1 for r in results if r["correct_nearest"])
    avg_error = sum(r["reconstruction_error"] for r in results) / len(results) if results else 0

    return json.dumps({
        "domain_id": "film_color_grading",
        "total_types": len(results),
        "correct_nearest_count": correct_count,
        "nearest_accuracy": round(correct_count / len(results), 3) if results else 0,
        "mean_reconstruction_error": round(avg_error, 4),
        "per_type_results": results,
    }, indent=2)


# ============================================================================
# PHASE 2.7: Attractor Visualization Prompt Generation (0 tokens)
# ============================================================================

@mcp.tool()
def list_grading_attractor_presets() -> str:
    """List all 7 attractor presets for grading visualization. Layer 2 (0 tokens)."""
    result = {}
    for aid, adata in GRADING_ATTRACTOR_PRESETS.items():
        vtype, vdist = _grading_nearest_visual_type(adata["state"])
        result[aid] = {"name": adata["name"], "description": adata["description"],
                       "basin_size": adata["basin_size"], "classification": adata["classification"],
                       "source_domains": adata["source_domains"], "state": adata["state"],
                       "nearest_visual_type": vtype, "visual_distance": round(vdist, 4)}
    return json.dumps({"attractor_presets": result, "total_presets": len(result),
                       "parameter_names": GRADING_PARAMETER_NAMES}, indent=2)


@mcp.tool()
def generate_grading_attractor_prompt(
    attractor_id: str = "", custom_state: Optional[Dict[str, float]] = None,
    mode: str = "composite", style_modifier: str = "", keyframe_count: int = 4,
) -> str:
    """
    Generate image generation prompt from attractor state or custom coordinates.

    Modes: composite (single blended), split_view (per category), sequence (keyframes).
    Layer 2: Deterministic prompt synthesis (0 tokens).
    """
    attractor_meta = None
    if custom_state is not None:
        for p in GRADING_PARAMETER_NAMES:
            if p not in custom_state:
                return json.dumps({"error": f"Missing: {p}", "required": GRADING_PARAMETER_NAMES})
        state = custom_state
    elif attractor_id in GRADING_ATTRACTOR_PRESETS:
        attractor_meta = GRADING_ATTRACTOR_PRESETS[attractor_id]
        state = attractor_meta["state"]
    else:
        return json.dumps({"error": "Provide attractor_id or custom_state",
                           "available": list(GRADING_ATTRACTOR_PRESETS.keys())})

    vtype, vdist = _grading_nearest_visual_type(state)
    vdata = GRADING_VISUAL_TYPES[vtype]
    vocab = _grading_select_vocabulary(state)
    nearest_canon, cdist = _grading_nearest_canonical(state)
    prefix = f"{style_modifier}, " if style_modifier else ""

    if mode == "composite":
        all_kw = list(vdata["keywords"])
        for cat_terms in vocab.values():
            all_kw.extend(cat_terms)
        seen = set()
        unique = [kw for kw in all_kw if kw not in seen and not seen.add(kw)]
        prompt = prefix + ", ".join(unique)
        return json.dumps({
            "mode": "composite", "prompt": prompt,
            "nearest_visual_type": vtype, "visual_distance": round(vdist, 4),
            "nearest_canonical_state": nearest_canon,
            "optical_properties": vdata["optical"], "color_associations": vdata["color_associations"],
            "attractor": {"id": attractor_id or "custom",
                          "name": attractor_meta["name"] if attractor_meta else "Custom State",
                          "basin_size": attractor_meta["basin_size"] if attractor_meta else None,
                          "classification": attractor_meta["classification"] if attractor_meta else "custom"},
            "state": {k: round(v, 4) for k, v in state.items()},
        }, indent=2)

    elif mode == "split_view":
        panels = {}
        for category, terms in vocab.items():
            panels[category] = {"prompt": prefix + ", ".join(terms), "terms": terms}
        return json.dumps({
            "mode": "split_view", "panels": panels,
            "nearest_visual_type": vtype, "visual_distance": round(vdist, 4),
            "optical_properties": vdata["optical"], "color_associations": vdata["color_associations"],
            "attractor": {"id": attractor_id or "custom",
                          "name": attractor_meta["name"] if attractor_meta else "Custom State",
                          "classification": attractor_meta["classification"] if attractor_meta else "custom"},
            "state": {k: round(v, 4) for k, v in state.items()},
        }, indent=2)

    elif mode == "sequence":
        best_preset, best_diff = None, float("inf")
        target_period = None
        if attractor_meta and attractor_meta.get("basin_size"):
            try:
                target_period = int(attractor_id.replace("period_", ""))
            except ValueError:
                pass
        if target_period is None:
            target_period = 30
        for pname, pcfg in GRADING_RHYTHMIC_PRESETS.items():
            diff = abs(pcfg["period"] - target_period)
            if diff < best_diff:
                best_diff = diff
                best_preset = pname
        cfg = GRADING_RHYTHMIC_PRESETS[best_preset]
        sa = GRADING_CANONICAL_STATES[cfg["state_a"]]
        sb = GRADING_CANONICAL_STATES[cfg["state_b"]]
        period = cfg["period"]
        step_size = max(1, period // keyframe_count)
        keyframes = []
        for ki in range(keyframe_count):
            step = (ki * step_size) % period
            t = step / period
            kf_state = _grading_interpolate_states(sa, sb, t, cfg["pattern"])
            kf_vtype, kf_vdist = _grading_nearest_visual_type(kf_state)
            kf_vdata = GRADING_VISUAL_TYPES[kf_vtype]
            kf_vocab = _grading_select_vocabulary(kf_state)
            all_kw = list(kf_vdata["keywords"])
            for cat_terms in kf_vocab.values():
                all_kw.extend(cat_terms)
            seen_kf = set()
            unique_kf = [kw for kw in all_kw if kw not in seen_kf and not seen_kf.add(kw)]
            keyframes.append({"keyframe": ki, "step": step, "phase": round(t, 4),
                              "prompt": prefix + ", ".join(unique_kf),
                              "nearest_visual_type": kf_vtype, "visual_distance": round(kf_vdist, 4),
                              "state": {k: round(v, 4) for k, v in kf_state.items()}})
        return json.dumps({
            "mode": "sequence", "preset_used": best_preset, "preset_period": period,
            "keyframe_count": keyframe_count, "keyframes": keyframes,
            "attractor": {"id": attractor_id or "custom",
                          "name": attractor_meta["name"] if attractor_meta else "Custom State",
                          "classification": attractor_meta["classification"] if attractor_meta else "custom"},
        }, indent=2)

    else:
        return json.dumps({"error": f"Unknown mode: {mode}", "available": ["composite", "split_view", "sequence"]})


@mcp.tool()
def generate_grading_sequence_prompts(
    preset_name: str, keyframe_count: int = 4, style_modifier: str = "",
) -> str:
    """Generate keyframe prompts from a Phase 2.6 rhythmic preset. Layer 2 (0 tokens)."""
    if preset_name not in GRADING_RHYTHMIC_PRESETS:
        return json.dumps({"error": f"Unknown: {preset_name}", "available": list(GRADING_RHYTHMIC_PRESETS.keys())})
    cfg = GRADING_RHYTHMIC_PRESETS[preset_name]
    sa = GRADING_CANONICAL_STATES[cfg["state_a"]]
    sb = GRADING_CANONICAL_STATES[cfg["state_b"]]
    period = cfg["period"]
    step_size = max(1, period // keyframe_count)
    prefix = f"{style_modifier}, " if style_modifier else ""
    keyframes = []
    for ki in range(keyframe_count):
        step = (ki * step_size) % period
        t = step / period
        kf_state = _grading_interpolate_states(sa, sb, t, cfg["pattern"])
        kf_vtype, kf_vdist = _grading_nearest_visual_type(kf_state)
        kf_vdata = GRADING_VISUAL_TYPES[kf_vtype]
        kf_vocab = _grading_select_vocabulary(kf_state)
        all_kw = list(kf_vdata["keywords"])
        for cat_terms in kf_vocab.values():
            all_kw.extend(cat_terms)
        seen = set()
        unique = [kw for kw in all_kw if kw not in seen and not seen.add(kw)]
        keyframes.append({"keyframe": ki, "step": step, "phase": round(t, 4),
                          "prompt": prefix + ", ".join(unique),
                          "nearest_visual_type": kf_vtype, "visual_distance": round(kf_vdist, 4),
                          "state": {k: round(v, 4) for k, v in kf_state.items()}})
    return json.dumps({"preset": preset_name, "period": period,
                       "keyframe_count": keyframe_count, "keyframes": keyframes}, indent=2)


# ============================================================================
# DOMAIN REGISTRY + SERVER INFO
# ============================================================================

@mcp.tool()
def get_grading_domain_registry_config() -> str:
    """Get domain config for Tier 4D emergent attractor discovery integration."""
    registry_presets = {}
    for name, cfg in GRADING_RHYTHMIC_PRESETS.items():
        registry_presets[name] = {"name": name, "period": cfg["period"],
                                  "state_a_id": cfg["state_a"], "state_b_id": cfg["state_b"],
                                  "pattern": cfg["pattern"], "description": cfg["description"]}
    registry_vocab = {}
    for vtype, vdata in GRADING_VISUAL_TYPES.items():
        registry_vocab[vtype] = vdata["keywords"]
    return json.dumps({
        "domain_id": "grading", "display_name": "Film Color Grading",
        "description": "DI colour science aesthetic composition — sensor-side complement to stage lighting",
        "mcp_server": "film-color-grading-mcp",
        "parameter_names": GRADING_PARAMETER_NAMES,
        "state_coordinates": GRADING_CANONICAL_STATES,
        "presets": registry_presets, "vocabulary": registry_vocab,
        "periods": sorted(set(c["period"] for c in GRADING_RHYTHMIC_PRESETS.values())),
        "attractor_presets": {aid: {"name": ad["name"], "basin_size": ad["basin_size"],
                                     "classification": ad["classification"], "state": ad["state"]}
                              for aid, ad in GRADING_ATTRACTOR_PRESETS.items()},
        "domain_registry_ready": True,
    }, indent=2)


@mcp.tool()
def get_server_info() -> str:
    """Get information about the Film Color Grading MCP server."""
    return json.dumps({
        "name": "Film Color Grading MCP",
        "version": "1.0.0-phase2.7+tier4d+decompose",
        "architecture": "three_layer_olog",
        "description": (
            "DI colour science composition with zero-cost enhancement. "
            "Sensor-side complement to stage-lighting-mcp — together they "
            "form the complete illumination-to-sensor pipeline."
        ),
        "domain_coverage": {
            "grading_styles": len(GRADING_STYLES),
            "film_stocks": len(FILM_STOCKS),
            "contrast_curves": len(CONTRAST_CURVES),
            "harmony_modes": len(COLOR_HARMONY_MODES),
            "canonical_states": len(GRADING_CANONICAL_STATES),
            "visual_types": len(GRADING_VISUAL_TYPES),
            "parameter_dimensions": GRADING_DIMENSIONALITY,
        },
        "phase_2_6": {
            "presets": list(GRADING_RHYTHMIC_PRESETS.keys()),
            "periods": sorted(set(c["period"] for c in GRADING_RHYTHMIC_PRESETS.values())),
        },
        "phase_2_7": {
            "attractors": list(GRADING_ATTRACTOR_PRESETS.keys()),
            "prompt_modes": ["composite", "split_view", "sequence"],
        },
        "pipeline_position": "Stage Lighting → [Scene] → Film Color Grading → [Final Image]",
        "decomposition": {
            "tool": "decompose_grading_from_description",
            "description": "Inverse pipeline: text description → 5D grading coordinates",
            "layer": "Layer 2 (0 tokens, deterministic)",
            "validation_tool": "validate_grading_decomposition_round_trip",
        },
        "cost_model": "0 tokens Layers 1-2, creative synthesis at Layer 3",
    }, indent=2)


if __name__ == "__main__":
    mcp.run()
