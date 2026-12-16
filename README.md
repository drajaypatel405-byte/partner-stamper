# Partner Stamper

Joins each partner's **header** and **footer** onto your image. One image in, one finished image per partner out.

## How the app knows which header and footer belong to which partner

Every partner gets **its own folder**. The folder name is the partner name, and inside it are one `header` image and one `footer` image:

```
PartnerStamper.exe
partners\
    Acme Corp\
        header.png
        footer.png
    Blue Studio\
        header.jpg
        footer.jpg
output\                 <- created automatically
    Acme Corp\poster_Acme Corp.png
    Blue Studio\poster_Blue Studio.png
```

You never set this up by hand: click **+ Add partner**, type the name, pick the header and footer, then click Save. The app copies them into the right folder.
To change a partner's header or footer later, select the partner and click **Edit** (or double-click it).

## Using it

1. **Add images…** – pick your main image(s).
2. Select partners (or **Select all**).
3. Choose a placement:
   - *Add above & below*: the header goes on top of the image and the footer below it, so the image gets taller.
   - *Place over top & bottom edge*: use this when your image already has empty header and footer areas.
4. Use **Preview** to check, then click **Generate**.

The header and footer are resized automatically to match the image's width, keeping their proportions. For the sharpest result, make them the same width as the main image.

## Building the .exe (on a Windows PC, one time)

1. Install Python from https://www.python.org/downloads/ and tick **"Add Python to PATH"** during setup.
2. Copy this folder to the Windows PC and double-click **`BUILD_EXE.bat`**.
3. Your app is `dist\PartnerStamper.exe`. Copy it anywhere; it creates its `partners` and `output` folders next to itself.
