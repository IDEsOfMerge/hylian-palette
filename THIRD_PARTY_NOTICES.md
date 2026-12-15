# Third-Party Notices & Colorimetry References

**Hylian Palette** is licensed under the MIT License (see [LICENSE](LICENSE)) and ships with **zero runtime or development npm dependencies**. All color-science calculations are implemented from scratch in `scripts/color-science.js`, `scripts/generate-explorer.js`, and `analysis/color_math.R` using the following published, permissively licensed or public-domain mathematical standards and peer-reviewed papers:

---

## 1. OKLab & OKLCH Perceptual Color Space
- **Author:** Björn Ottosson (2020)
- **Reference:** *"A perceptual color space for image processing"* — <https://bottosson.github.io/posts/oklab/>
- **License:** Public Domain / MIT License (explicitly dedicated to the public domain and dual-licensed under MIT by the author)
- **Usage:** Perceptual color synthesis, OKLCH gamut mapping, perceptual mixing (`oklchMix`), and signed perceptual lightness contrast (`oklabDeltaL`, `ΔL = L_bg − L_fg`).

## 2. WCAG 2.1 Relative Luminance & Contrast Ratio
- **Publisher:** World Wide Web Consortium (W3C)
- **Reference:** *Web Content Accessibility Guidelines (WCAG) 2.1*, W3C Recommendation (5 June 2018) — <https://www.w3.org/TR/WCAG21/>
- **Standard:** Open W3C Recommendation (incorporating IEC 61966-2-1 sRGB transfer functions)
- **Usage:** Relative luminance (`relLuminance`) and contrast ratio (`contrastRatio`) enforcement (`≥ 4.5:1` AA across all 720 foreground/syntax tokens and 576 ANSI terminal tokens).

## 3. CIE 1976 L\*a\*b\* & CIEDE2000 (ΔE₀₀)
- **Publishers / Authors:** International Commission on Illumination (CIE); Gaurav Sharma, Wencheng Wu, and Edul N. Dalal (2005)
- **Reference:** *"The CIEDE2000 Color-Difference Formula: Implementation Notes, Supplementary Test Data, and Mathematical Observations"*, *Color Research & Application*, 30(1): 21–30, doi:[10.1002/col.20070](https://doi.org/10.1002/col.20070)
- **Standard:** ISO/CIE 11664-6:2014 published mathematical color-difference formula
- **Usage:** Perceptual syntax distinctness auditing (`ΔE₀₀ ≥ 8.5`), pairwise inter-theme similarity (`theme-metadata.json`), Classical MDS maps, and Ward hierarchical clustering.

## 4. Physiological Dichromacy Simulation (Machado, Oliveira & Fernandes, 2009)
- **Authors:** Gustavo M. Machado, Manuel M. Oliveira, and Leandro A. F. Fernandes (2009)
- **Reference:** *"A Physiologically-based Model for Simulation of Color Vision Deficiency"*, *IEEE Transactions on Visualization and Computer Graphics (IEEE TVCG)*, 15(6): 1291–1298, doi:[10.1109/TVCG.2009.113](https://doi.org/10.1109/TVCG.2009.113)
- **Usage:** Full-severity (`1.0`) linear-sRGB cone-projection matrices (`CVD_MATRICES`) for protanopia, deuteranopia, and tritanopia auditing and live simulation inside the Interactive Explorer.

---

## Trademark & Fan Tribute Notice

*Hylian Palette* is an independent, unofficial fan-made project created to celebrate the 40th anniversary of *The Legend of Zelda* (1986–2026). It is **not affiliated with, sponsored by, or endorsed by Nintendo Co., Ltd.** All visual assets in this repository (including the faceted geometric crystal prism icon, banners, diagrams, swatches, and plots) are algorithmically generated from hex coordinates and geometric primitives with zero copyrighted game artwork, sprites, or logos.
