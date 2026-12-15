# Rendering the presentation images

`hero.html`, `flow.html` and `status.html` are the sources of `../hero.png`,
`../flow.png` and `../screenshot-status.png` (1920x1080). Render each with
headless Edge from this folder:

```powershell
& "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe" --headless=new --disable-gpu `
  --hide-scrollbars --window-size=1920,1080 --screenshot="$PWD\..\hero.png" ([Uri]"$PWD\hero.html").AbsoluteUri
```

`status.html` holds real `backroom-forge status` output with paths shortened;
regenerate it from a fresh run when the status format changes.
