<!--
Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.16.0
© 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
-->

# Deploy xprobe (Static Web App)

**xprobe** is a client-side static Progressive Web App (PWA). The user's browser does schematic PDF rendering, PCB parsing, netlist parsing, and BOM parsing locally. It also does 3D WebGL2 rendering, Live AR OpenCV.js tracking, and cross-probing locally. No backend server, database, or Node.js runtime is necessary.

---

## 1. Deployment Package

Download `xprobe_Web_v1.16.0.zip` from **GitHub Releases**, or build it locally into `release/1.16.0/xprobe_Web_v1.16.0.zip` with `python3 source/build_all.py`.

This archive contains the static files from `viewer/` with `index.html` at the archive root:

```text
xprobe_Web_v1.16.0.zip
├── _headers                        # Security headers (HSTS, CSP, Permissions-Policy)
├── app.js                          # Viewer application and cross-probe logic
├── index.html                      # Application HTML shell (no inline scripts)
├── llms.txt                        # AI answer-engine summary of xprobe
├── manifest.webmanifest            # PWA install manifest
├── processor.js                    # Offline CAD, BOM, netlist, and 3D model parser
├── robots.txt                      # Search and AI crawler rules
├── sitemap.xml                     # XML sitemap for search engines
├── sw.js                           # Service Worker for offline cache and updates
├── version.json                    # Uncached version metadata for update checks
├── vendor/
│   ├── ar_engine.js                # Offline Live AR tracking and target PDF generator
│   ├── opencv.js                   # Vendored OpenCV.js v4.10.0 (WASM)
│   ├── pdf.min.mjs                 # Vendored Mozilla PDF.js v4.10.38 library
│   └── pdf.worker.min.mjs          # Vendored Mozilla PDF.js v4.10.38 web worker
├── fonts/
│   ├── roboto-400.woff2            # Vendored Roboto Regular font
│   ├── roboto-600.woff2            # Vendored Roboto SemiBold font
│   ├── roboto-mono-400.woff2       # Vendored Roboto Mono Regular font
│   ├── roboto-mono-600.woff2       # Vendored Roboto Mono SemiBold font
│   ├── roboto-mono-700.woff2       # Vendored Roboto Mono Bold font
│   ├── space-grotesk-500.woff2     # Vendored Space Grotesk Medium font
│   └── space-grotesk-700.woff2     # Vendored Space Grotesk Bold font
├── howto/
│   ├── mode-cross-probe.webp
│   ├── mode-schematic.webp
│   ├── mode-pcb.webp
│   ├── mode-3d.webp
│   └── mode-ar.webp
└── icons/
    ├── icon.svg
    ├── apple-touch-icon.png
    ├── icon-192.png
    ├── icon-512.png
    ├── buycoffee-primary--en.png
    └── buycoffee-white--en.png
```

NOTE: All file paths in xprobe are relative (`./`). You can host xprobe at a domain root (`https://viewer.example.com/`) or at a subpath (`https://example.com/xprobe/`) without a rebuild.

---

## 2. Hosting and Security Requirements

1. **HTTPS, HTTP Redirect, and HSTS:**
   HTTPS (`https://`) is necessary for Service Workers, PWA installation, and Live AR camera access. Always redirect `http://` requests to `https://` and send the `Strict-Transport-Security` header.
2. **Cloudflare Configuration (when proxied through Cloudflare):**
   - Set **SSL/TLS → Edge Certificates → Always Use HTTPS** to **ON**.
   - Set **SSL/TLS → Edge Certificates → HTTP Strict Transport Security (HSTS)** to **ON** (`max-age=31536000; includeSubDomains`).
   - Disable **Bot Fight Mode** and **JavaScript Detections** for the viewer hostname. Cloudflare then does not inject inline `/cdn-cgi/challenge-platform/` scripts. Those scripts can conflict with the Content Security Policy or enter the Service Worker cache.
3. **MIME Types:**
   Configure your web server to send the correct `Content-Type` header for these extensions:
   - `.mjs` → `application/javascript`
   - `.webmanifest` → `application/manifest+json`
   - `.svg` → `image/svg+xml`
   - `.woff2` → `font/woff2`
   - `.webp` → `image/webp`
4. **Cache Control for the Service Worker:**
   Do not set immutable cache headers on `sw.js` or `version.json`. Send `Cache-Control: no-cache, no-store, must-revalidate` for `sw.js` and `version.json` so browsers find new versions.

---

## 3. Deployment Methods

### Method A: Static Cloud Hosts (Netlify, Cloudflare Pages, Vercel)

1. Unpack `xprobe_Web_v1.16.0.zip` into a folder (or use the local `viewer/` folder directly).
2. Deploy the folder with one of these methods:
   - **Netlify Drop:** Drag the unpacked folder onto [app.netlify.com/drop](https://app.netlify.com/drop).
   - **Cloudflare Pages:** Make a project, select **Upload assets**, and upload the unpacked folder (or connect the Git repository with publish directory `viewer`).
   - **Vercel:** Run `npx vercel --prod` in the unpacked folder.

### Method B: Self-Hosted Nginx (Internal HTTPS Server)

1. Unpack the package to your web root:
   ```bash
   sudo mkdir -p /var/www/xprobe
   sudo unzip xprobe_Web_v1.16.0.zip -d /var/www/xprobe
   ```
2. Configure Nginx to redirect HTTP to HTTPS, map `.mjs`, `.woff2`, and `.webp`, and send all security headers:
   ```nginx
   server {
       listen 80;
       server_name viewer.example.com;
       return 301 https://$host$request_uri;
   }

   server {
       listen 443 ssl http2;
       server_name viewer.example.com;

       ssl_certificate     /etc/ssl/certs/viewer.crt;
       ssl_certificate_key /etc/ssl/private/viewer.key;

       root /var/www/xprobe;
       index index.html;

       add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
       add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob:; worker-src 'self' blob:; connect-src 'self' data: blob:; font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests" always;
       add_header X-Frame-Options "DENY" always;
       add_header X-Content-Type-Options "nosniff" always;
       add_header Referrer-Policy "no-referrer" always;
       add_header Permissions-Policy "camera=(self), microphone=(), geolocation=(), payment=(), usb=(), bluetooth=()" always;
       add_header Cross-Origin-Opener-Policy "same-origin" always;
       add_header Cross-Origin-Resource-Policy "same-origin" always;

       types {
           text/html                             html htm;
           text/css                              css;
           application/javascript                js mjs;
           application/manifest+json             webmanifest;
           font/woff2                            woff2;
           image/png                             png;
           image/svg+xml                         svg;
           image/webp                            webp;
       }

       error_page 404 /404.html;

       location = /404.html {
           internal;
       }

       location = /_headers {
           return 404;
       }

       location ~ /(sw\.js|version\.json)$ {
           # Nginx drops inherited server-level add_header directives whenever a location defines any add_header.
           add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
           add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob:; worker-src 'self' blob:; connect-src 'self' data: blob:; font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests" always;
           add_header X-Frame-Options "DENY" always;
           add_header X-Content-Type-Options "nosniff" always;
           add_header Referrer-Policy "no-referrer" always;
           add_header Permissions-Policy "camera=(self), microphone=(), geolocation=(), payment=(), usb=(), bluetooth=()" always;
           add_header Cross-Origin-Opener-Policy "same-origin" always;
           add_header Cross-Origin-Resource-Policy "same-origin" always;
           add_header Cache-Control "no-cache, no-store, must-revalidate" always;
       }

       location / {
           try_files $uri $uri/ =404;
       }
   }
   ```
3. Do a syntax test and reload Nginx:
   ```bash
   sudo nginx -t && sudo systemctl reload nginx
   ```

### Method C: Local Developer Preview

Start the local test server on `http://127.0.0.1`:

```bash
python3 source/launch_viewer.py --open
```

As an alternative, serve the extracted package with Python:

```bash
mkdir -p /tmp/xprobe-web && unzip -q release/1.16.0/xprobe_Web_v1.16.0.zip -d /tmp/xprobe-web
python3 -m http.server 8080 --directory /tmp/xprobe-web
```

---

## 4. Verification After Deployment

Open the deployed `https://` URL in Chrome or Edge DevTools and do these checks:

1. **Console and Network:** Make sure that there are no 404 errors or MIME errors for these files:
   - `./vendor/pdf.min.mjs`, `./vendor/pdf.worker.min.mjs`, and `./vendor/opencv.js`
   - Bundled fonts in `./fonts/` (`roboto-400.woff2`, `roboto-600.woff2`, `roboto-mono-400.woff2`, `roboto-mono-600.woff2`, `roboto-mono-700.woff2`, `space-grotesk-500.woff2`, `space-grotesk-700.woff2`)
2. **Application → Service Workers:** Make sure that `sw.js` is activated and active.
3. **Application → Manifest:** Make sure that `manifest.webmanifest` opens with no errors and shows the 192×192 and 512×512 icons.
4. **Offline Check:** Set **Offline** in DevTools → Network and reload the page. Make sure that xprobe opens from the Service Worker cache.
5. **Install Check:** Select the install option for your platform:
   - **Desktop or Android:** Click **Install app** in the address bar.
   - **iOS Safari:** Tap **Share → Add to Home Screen**.
   - **macOS Safari:** Click **File → Add to Dock**.

---

## 5. Rebuild the Web Package

To rebuild `viewer/` and `release/1.16.0/xprobe_Web_v1.16.0.zip` for version `1.16.0`:

```bash
python3 source/build_all.py --version 1.16.0 --skip-apk
```
