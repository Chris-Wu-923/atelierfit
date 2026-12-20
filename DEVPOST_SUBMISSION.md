# AtelierFit

## Elevator pitch

Try on a jacket, compare six sizes and count the outfits it makes with the clothes you already own.

## Track

Try-On Commerce

## Inspiration

A cropped jacket can look great in a product photo and still leave two questions unanswered. Will the shoulders feel tight? Will it work with anything in my closet? AtelierFit brings those questions into the same fitting session as the visual preview.

## What it does

A shopper picks a garment, compares the silhouette with a draggable divider and checks fit at the shoulder, chest, waist and hem. The size table shows what changes when the shopper moves up or down a size. A wardrobe panel estimates how many outfits work with the piece and how much a wear might cost.

Try the cropped jacket on Frame 02. Size S scores 96 out of 100, only four points ahead of M. The shoulder measurement shows 5.5 cm of extra room. Removing one pair of trousers drops the outfit count from two to one, even as the average pairing score improves. That trade-off is easy to miss if the shopper sees only a score.

Retailers can enter order volume, order value, return rate and handling cost to explore a hypothetical change in returns. The interface shows the assumptions behind the cost and emissions estimates.

## How we built it

This hackathon build combines a Python server, a Clothsy AI v1 client, a measurement-based fit engine and a browser studio. In Live Mode, the server checks the account, uploads the images after consent and starts a try-on with an idempotency key. It can wait synchronously or poll a pending job. The result appears as a labeled AI preview beside the original.

The local demo uses illustrated mannequins so the sizing and wardrobe tools can be tested without sharing photos or consuming credits. The fit engine reads a catalog size chart and shopper measurements independently of the generated image.

## Challenges and what we learned

A convincing image can suggest more precision than it contains. We kept the source of each number visible and made the fit score respond to measurements. We also clear the previous comparison and consent when the shopper changes inputs. This prevents an old result from being presented as the new garment.

## Testing access

Run `python server.py` with Python 3.12 and open `http://127.0.0.1:8765/`. No account is needed for Demo Mode. Use the cropped jacket and Frame 02, confirm consent, generate a preview, then explore Fit Analyzer and Capsule & Impact.

For Live Mode, open **Configure Clothsy key**, paste a developer key and click **Verify & enable Live Mode**. Upload a consenting adult’s photo, choose or upload a garment, confirm consent and select **Run Clothsy Live Try-On**. A finished render uses a Clothsy credit. Select **Return to Demo Mode** in settings to disconnect.

## Accomplishments and next steps

All 31 automated tests pass. The key, upload, job and result flows were tested with simulated provider responses. The video demonstrates local illustrations. Live image quality and latency still need a credentialed run. The next study would compare size choices with actual fitting-room feedback and test the return assumptions against store data.

## Built with

Python 3.12, Clothsy AI API, JavaScript, HTML5 Canvas, CSS, unittest and Playwright.

## AI-assisted development disclosure

AI coding agents contributed substantially to the application code, API integration, interface, test suite, debugging, English copy and automated demo capture. The local illustrations are drawn in Canvas. Clothsy AI generates the Live Mode previews. All fit, wardrobe and retailer estimates use explicit rules.
