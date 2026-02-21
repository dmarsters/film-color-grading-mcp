# Film Color Grading MCP Server

**Category**: Aesthetic Domain Brick  
**Version**: 1.0.0 (Phase 2.7 + Tier 4D)  
**Architecture**: Three-layer olog  
**Cost Model**: 0 tokens Layers 1–2, creative synthesis at Layer 3

## Overview

DI (Digital Intermediate) colour science composition that maps the full range of cinematic color grading — from LOG flat capture through to hyper-vivid Technicolor — using deterministic taxonomies drawn from professional colorist workflows, ASC CDL, ACES colour science, and established film stock characteristics.

**Pipeline position**: This is the **sensor-side** complement to `stage-lighting-mcp`. Lighting defines where light comes from and how hard it is; color grading defines what the light *feels like* after it hits the sensor. Together they complete the full illumination-to-sensor pipeline:

```
Stage Lighting → [Scene] → Film Color Grading → [Final Image]
```

## Domain Taxonomy

### 11 Grading Styles

| Style | Mood | Era |
|---|---|---|
| Teal & Orange | Energetic, commercial | 2000s–present |
| Bleach Bypass | Gritty, documentary | 1990s–2000s |
| Technicolor | Magical, nostalgic | 1930s–60s, revived |
| Desaturated Noir | Brooding, elegant | Classic → neo-noir |
| Golden Hour | Romantic, contemplative | Perennial |
| Day for Night | Nocturnal, isolated | Classic → modern |
| Cross-Processed | Edgy, fashion-forward | 1990s |
| Pastel / Portra | Gentle, intimate, indie | 2010s–present |
| LOG / Flat | Neutral, pre-creative | Digital cinema |
| Inverted Split | Alien, atmospheric | Art-house |
| Film Print | Cinematic, analogue warmth | Pre-digital |

Each style includes full **lift/gamma/gain** RGB offset values, reference films, and 5 characteristic visual descriptors.

### 8 Film Stocks

Kodak Vision3 500T (5219) · Kodak Vision3 250D (5207) · Fuji Eterna Vivid · Kodak Portra 400 · Kodak Ektar 100 · Ilford HP5 Plus · Kodachrome 64 · CineStill 800T

### 6 Contrast Curves

Linear · Gentle S · Strong S · Lifted Blacks · Crushed · Highlight Bloom

### 5 Color Harmony Modes

Monochromatic · Analogous · Complementary Split · Triadic · Split Complementary

### 5D Parameter Space

| Parameter | Range | Meaning |
|---|---|---|
| `shadow_warmth` | 0–1 | Cool blue shadows → warm amber shadows |
| `highlight_warmth` | 0–1 | Cool blue highlights → warm gold highlights |
| `saturation_level` | 0–1 | Monochrome → hyper-vivid |
| `contrast_curve` | 0–1 | Flat LOG → crushed extreme |
| `color_split` | 0–1 | Monochromatic → max complementary split |

### 10 Canonical States

`teal_orange` · `bleach_bypass` · `technicolor` · `desaturated_noir` · `golden_hour` · `day_for_night` · `cross_processed` · `pastel_portra` · `log_flat` · `film_print`

### 6 Visual Types

`warm_immersive` · `cold_clinical` · `complementary_pop` · `faded_nostalgic` · `vivid_theatrical` · `gritty_desaturated`

## Phase 2.6 — Rhythmic Presets

| Preset | Period | States | Pattern | Role |
|---|---|---|---|---|
| `warmth_shift` | 16 | bleach_bypass ↔ golden_hour | sinusoidal | Shared with patina period 16 |
| `contrast_breathing` | 18 | log_flat ↔ bleach_bypass | triangular | Shared nuclear/splash/patina |
| `saturation_pulse` | 22 | desaturated_noir ↔ technicolor | sinusoidal | Shared catastrophe/heraldic/splash |
| `complementary_drift` | 24 | teal_orange ↔ pastel_portra | sinusoidal | Shared with patina period 24 |
| `mood_cycle` | 30 | day_for_night ↔ golden_hour | sinusoidal | **LCM hub** full-system sync |

## Phase 2.7 — Attractor Presets

| Preset | Basin | Class | Character |
|---|---|---|---|
| `period_30` | 11.6% | lcm_sync | Golden-hour warmth — natural-light cinema |
| `period_29` | 8.4% | lcm_sync | Film-print warmth — emergent projected quality |
| `period_19` | 7.4% | novel | Cross-processed edge — subtle perceptual unease |
| `period_28` | 2.4% | novel | Bleach/vivid tension — colour breaking through grey |
| `period_60` | 4.0% | harmonic | Full style repertoire long cycle |
| `bifurcation_edge` | — | curated | Warm/cool tipping point — maximum ambiguity |
| `organic_complexity` | — | curated | Projected film ideal — platonic 'cinematic' |

## Tool Catalog (23 tools)

### Layer 1 — Pure Taxonomy (0 tokens)

| Tool | Purpose |
|---|---|
| `list_grading_styles` | All 11 grading styles |
| `get_grading_style_details` | Full spec with lift/gamma/gain |
| `list_film_stocks` | All 8 film stock emulations |
| `get_film_stock_details` | Full spec for one stock |
| `list_contrast_curves` | All 6 curve types |
| `list_color_harmony_modes` | All 5 harmony modes |
| `get_asc_cdl_reference` | ASC CDL parameter reference |
| `get_grading_canonical_states` | 10 canonical states with 5D coords |
| `get_grading_visual_types` | 6 visual types with keywords + optical |

### Layer 2 — Deterministic Mapping (0 tokens)

| Tool | Purpose |
|---|---|
| `classify_grading_intent` | Intent → style + mood + lift/gamma/gain |
| `map_grading_parameters` | Style → visual parameters + vocabulary |
| `list_grading_rhythmic_presets` | 5 Phase 2.6 preset catalog |
| `apply_grading_rhythmic_preset` | Generate full oscillation sequence |
| `generate_grading_rhythmic_sequence` | Custom oscillation between any two states |
| `compute_grading_distance` | 5D Euclidean distance between states |
| `compute_grading_trajectory` | Smooth morphospace trajectory |
| `extract_grading_visual_vocabulary` | Coords → image-gen keywords + optical |
| `list_grading_attractor_presets` | 7 Phase 2.7 attractor catalog |
| `generate_grading_attractor_prompt` | Attractor → composite/split/sequence prompt |
| `generate_grading_sequence_prompts` | Rhythmic preset → keyframe prompts |

### Layer 3 — Claude Synthesis Interface

| Tool | Purpose |
|---|---|
| `enhance_grading_prompt` | Full enhancement package for Claude composition |

### Utility

| Tool | Purpose |
|---|---|
| `get_grading_domain_registry_config` | Tier 4D integration data |
| `get_server_info` | Server metadata and capabilities |

## Deployment

### FastMCP Cloud

```bash
fastmcp deploy film_color_grading_mcp.py:mcp
```

### Local

```bash
pip install fastmcp
python film_color_grading_mcp.py
```

## Usage Workflow

```
1. classify_grading_intent("warm golden sunset look, romantic")
   → style: golden_hour, mood: romantic, lift/gamma/gain values

2. map_grading_parameters(style_id="golden_hour", intensity="dramatic")
   → visual type, vocabulary, contrast curve, color harmony, optical properties

3. enhance_grading_prompt(user_intent="...", intensity="dramatic")
   → complete structured data for Claude to synthesize final prompt
```

## Functorial Connections

- **Stage Lighting × Color Grading**: Complete illumination pipeline — source-side × sensor-side
- **Color Grading × Patina Weathering**: How aged surfaces read under different colour temperatures
- **Color Grading × Catastrophe Morph**: Phase transitions in colour split intensity
- **Color Grading × Splash Aesthetics**: How fluid dynamics render under different saturation/contrast

## Compatible Servers

`stage-lighting-mcp` · `patina-weathering-mcp` · `catastrophe-morph-mcp` · `diatom-morphology-mcp` · `surface-design-aesthetics` · `microscopy-aesthetics-mcp` · `splash-aesthetics-mcp` · `aesthetic-dynamics-core` · `composition-graph-mcp`

## Science Foundation

ASC CDL colour correction · ACES colour management · Kodak/Fuji print stock sensitometry · Three-strip Technicolor dye-transfer process · Professional DI colorist workflows
