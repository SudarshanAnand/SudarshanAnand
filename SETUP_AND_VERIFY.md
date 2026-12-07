# GitHub Profile Repository Setup & Customization Guide

This directory (`SudarshanAnand/`) is ready to become your **GitHub Profile README repository** (`github.com/SudarshanAnand/SudarshanAnand`).

## 1. Add Any Private LinkedIn Skills Not Visible Publicly
Because LinkedIn's public view hides the **Skills** tab behind login, review `README.md` and `assets/tech-matrix-*.svg` and add any additional languages, frameworks, or databases you want highlighted (e.g., Python libraries, React/Next.js, PostgreSQL, Docker, Rust, C++, etc.).

## 2. Push to GitHub (`SudarshanAnand/SudarshanAnand`)
1. On GitHub, create a **new public repository** named **`SudarshanAnand`** (exact match to your username). Do not initialize it with a README if pushing from local.
2. In PowerShell inside this folder:
   ```powershell
   git init -b main
   git add .
   git commit -m "feat: launch animated 3D/SVG/edge-API GitHub profile"
   git remote add origin https://github.com/SudarshanAnand/SudarshanAnand.git
   git push -u origin main
   ```
3. Enable **Workflow Read & Write Permissions** for the daily pulse bot:
   - Go to `https://github.com/SudarshanAnand/SudarshanAnand/settings/actions`
   - Under **Workflow permissions**, select **Read and write permissions** and save.
   - Run **Profile Pulse Sync** once manually from the **Actions** tab to verify.

## 3. Re-generating 3D GIFs
If you want to tweak colors, frame rate, or resolution of `assets/neural-prism-3d.gif` or `assets/harmonic-wave-3d.gif`:
```powershell
python scripts/generate_3d_gifs.py
```

## 4. Pinning & Bio Polish
- Pin `SudarshanAnand/analogouscolors` alongside your top `AnalogousColors` org packages on `github.com/SudarshanAnand`.
- Update your GitHub profile bio & website using `LINKEDIN_AND_X_POSITIONING.md`.
