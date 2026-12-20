# AtelierFit

Compare a jacket on a shopper, check where each size leaves room and see how many outfits it unlocks. The included catalog has four garments, six sizes per garment, three mannequin presets and six wardrobe staples.

![Local before and after comparison](screenshots/studio-desktop.png)

[Watch the captioned demo](demo.mp4) · [Browse the desktop and phone screenshots](screenshots/)

## Run locally

Use Python 3.12 and a modern browser. All runtime dependencies are in the standard library.

```sh
python server.py
```

Open [AtelierFit](http://127.0.0.1:8765/). If that port is busy, run `python server.py --port 8766` and open the corresponding address. Stop with Ctrl+C. This is a single-user local application. Keep it bound to loopback.

## Try the demo without a key

A fresh checkout starts in **Demo Mode** (mock mode). No signup, uploads, network service or credits are required.

1. Choose **Open fitting studio**, **Boxy Cropped Raw Selvedge Jacket** and **Frame 02**.
2. Use the built-in illustration, confirm the consent box and click **Generate virtual try-on**. Drag the divider to compare the two drawings.
3. Open **Fit Analyzer**. Size S leads M by four points for this preset. Move chest from 90 to 110 cm. The size ranking and zone gauges respond to the change.
4. Open **Capsule & Impact**. Deselect the pleated trousers. The number of outfits drops even though the average pairing score rises. Change monthly orders to explore a retailer scenario.

## Switch to Clothsy Live Mode

1. Create a developer key under **Developer API** in the [Clothsy AI platform](https://clothsyai.fabricvton.com/). See the [API guide](https://clothsyai.fabricvton.com/docs/api/) for image requirements and credit usage.
2. Click **Configure Clothsy key**, paste the key into the password field and click **Verify & enable Live Mode**. The local Python server checks the account and returns the balance. Close the drawer.
3. Select a garment or upload a garment photo. Upload a clear portrait of a consenting adult. Use JPEG or PNG files up to 4 MB each. Only use images you have permission to process.
4. Choose asynchronous or synchronous dispatch. Confirm adult consent and click **Run Clothsy Live Try-On**. This sends the image pair to Clothsy and can consume a credit. The returned AI preview appears in the comparison frame.
5. Open the mode button and choose **Return to Demo Mode** to clear the server's in-memory key. Reload the page to clear local photo selections.

Alternatively, set `CLOTHSY_API_KEY` in the server environment or copy `.env.example` to a private `.env` and fill in the empty value before starting. A configured environment enables Live Mode at startup. Use **Refresh remaining credits** to check the account. Remove the setting before restarting to stay in Demo Mode. Never commit a filled environment file.

## How it works

- **Image preview** — The browser prepares images locally. The Python client uploads the pair to `POST /images`, sends image IDs and consent with an idempotency header to `POST /tryons`, and checks `GET /tryons/{id}` every 2.5 seconds. The synchronous option uses `POST /tryons/sync`. The browser displays the returned image URL with an AI label. The mock flow draws local Canvas illustrations.
- **Fit** — The engine subtracts body measurements from garment dimensions to estimate room at the shoulder, chest and waist. Length is compared with a height-based target. Cut, stretch and fit preference affect the ranking. Uploaded photos only change the preview. Numeric estimates still use the selected catalog chart.
- **Wardrobe** — Pairing scores weight color harmony at 42%, proportions at 33% and context at 25%. Estimated cost per wear divides price by projected annual wears.
- **Retail scenario** — The calculator multiplies annual returns by an assumed 68% fit-related share, 48% adoption and 35% reduction among adopters. Each avoided return saves the chosen handling cost plus an assumed 14% of order value and 4.2 kg CO₂e. The separate fit model assumes a 66% reduction in visual uncertainty after a preview. These are editable code assumptions. Sales, returns and emissions have not been measured.

## Tests and privacy

```sh
python -B -m unittest discover -v
```

The 31 tests cover size ranking, wardrobe selection, scenario arithmetic, image validation, consent, retries, simulated Clothsy responses and local HTTP requests. Browser checks exercised desktop and mobile layouts, key verification, result display and disconnection with simulated provider responses. No paid generation was performed.

The interface clears a submitted key and the server returns only a fixed mask. The server shares its in-memory configuration across tabs. It does not write uploaded photos to disk. In Live Mode, images are processed by Clothsy under its own policies. The repository contains synthetic catalog data and illustrated demo frames.

## Development and license

AI coding assistants contributed to the Python client, scoring models, interface, tests, debugging, documentation and demo automation. Clothsy AI supplies generated previews only when Live Mode is used.

[MIT License](LICENSE)
