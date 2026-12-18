# dial-up hearts

Nineteen themes for [Yapfast](https://yapfast.com): a few emo / Y2K ones with
moving backgrounds, the 2016 look of a certain blurple chat app, the most
downloaded BetterDiscord themes rebuilt for Yapfast, and some of my own.

Every theme ships its own sounds — message, mention, join/leave, mute, the
call ringtone and all the little interface clicks — so switching themes
changes how the app sounds, not only how it looks. A lot of them also bring
their own icon set and fonts.

![all the themes](docs/all.png)

## The themes

**Emo / Y2K, moving backgrounds**

| | Theme | What it is |
|---|---|---|
| <img src="themes/mascara-rain/preview.png" width="220"> | **Mascara Rain** · dark | Pink rain falling behind the chat, a smudge of eyeliner at the bottom of the channel list, scanlines. Notifications sound like glass. Ringtone is a sad little minor arpeggio. |
| <img src="themes/glitter-pager/preview.png" width="220"> | **Glitter Pager** · dark | Bubblegum gradient bubbles, foil shine on profile cards, sparkles when you send. Ringtone is a fake polyphonic phone. |
| <img src="themes/aqua-disc/preview.png" width="220"> | **Aqua Disc** · light | Light moving through water behind the messages, bubbles floating up, frosted glass menus. Everything sounds like drops and glass. |
| <img src="themes/scene-kid-checkers/preview.png" width="220"> | **Scene Kid Checkers** · dark | Lime and fuchsia on black, a checkerboard sliding slowly behind the channel list, names cut out of magazines, scraps flying when you send. |
| <img src="themes/neon-drive/preview.png" width="220"> | **Neon Drive** · dark | Synthwave: a striped sun sinking behind a magenta grid that keeps rolling towards you under the chat. Laser blips and an arpeggiated ring. |

**BetterDiscord favourites, rebuilt for Yapfast**

These are the most downloaded themes on
[betterdiscord.app](https://betterdiscord.app/themes) whose licences allow
it. Yapfast themes aren't CSS, so nothing could be copied straight across:
the colours, shapes and feel were carried over by hand, and the wallpapers,
icons and sounds are new. Each folder's `LICENSE` credits the original and
includes its licence. All credit for the designs goes to their authors.

| | Theme | Original |
|---|---|---|
| <img src="themes/clearvision/preview.png" width="220"> | **ClearVision Yap** · dark + light | [ClearVision](https://github.com/ClearVision/ClearVision-v7) by NyxIsBad (Apache-2.0). See-through panels over a blue crystal wallpaper, solid blue selected channels. |
| <img src="themes/frosted-glass/preview.png" width="220"> | **Frosted Glass Yap** · dark | [Frosted Glass](https://github.com/DiscordStyles/FrostedGlass) by Gibbu (MIT). The whole client on a slowly moving purple-to-blue blur with bokeh lights. |
| <img src="themes/softx/preview.png" width="220"> | **SoftX Yap** · dark | [SoftX](https://github.com/DiscordStyles/SoftX) by Gibbu (MIT). Soft, comfy, mint glow, blurred abstract wallpaper, big avatars. |
| <img src="themes/midnight/preview.png" width="220"> | **Midnight Yap** · dark | [midnight](https://github.com/refact0r/midnight-discord) by refact0r (MIT). Blue-grey night colours, rounded panels, a faint moonlight glow. |
| <img src="themes/system24/preview.png" width="220"> | **System24 Yap** · dark | [system24](https://github.com/refact0r/system24) by refact0r (MIT). Terminal look: grey monospace, square panels, lilac accent, PC-speaker beeps. |
| <img src="themes/amoled-cord/preview.png" width="220"> | **AMOLED Yap** · dark | [AMOLED-Cord](https://github.com/LuckFire/amoled-cord) by LuckFire (MIT). True black everywhere. |
| <img src="themes/t1/preview.png" width="220"> | **T1 Yap** · dark | [T1](https://github.com/Eight-P/BD.8P) by Eight_P (MIT). The server bar moves to the top and the window sits on a picture (a city at dusk). |
| <img src="themes/tokyo-night/preview.png" width="220"> | **Tokyo Night Yap** · dark | The [Tokyo Night](https://github.com/tokyo-night/tokyo-night-vscode-theme) colours by Enkia (MIT), which Ashtrath ported to BetterDiscord. |

**Inspired by, not ported**

Some popular themes don't come with a licence, so their code and artwork
can't be reused. These take the idea and are built from scratch:

| | Theme | What it is |
|---|---|---|
| <img src="themes/old-blurple/preview.png" width="220"> | **Old Blurple '16** · dark + light | The 2016 look that [DTM-16](https://github.com/XYZenix/DTM-16) by 11pixels brings back: `#1e2124` server bar, `#2e3136` channels, `#36393e` chat, `#7289da` accent, round servers, thin icons, and the old light mode. |
| <img src="themes/green-room/preview.png" width="220"> | **Green Room** · dark | A music-app look in the spirit of CapnKitten's [Spotify Discord](https://github.com/CapnKitten/BetterDiscord/tree/master/Themes/Spotify-Discord): black cards, bright green, pill buttons, a round message bar, bold icons. |

**More of mine**

| | Theme | What it is |
|---|---|---|
| <img src="themes/mono-press/preview.png" width="220"> | **Mono Press** · light + dark | Black ink on white paper and nothing else. Newspaper headings, typewriter labels, hard rules, typewriter clacks. |
| <img src="themes/soft-aluminium/preview.png" width="220"> | **Soft Aluminium** · light + dark | A tidy desktop look: frosted panels over a sunset-dune wallpaper, blue bubbles, springy motion, marimba chimes. |
| <img src="themes/fresh-yap/preview.png" width="220"> | **Fresh Yap** · dark | Clean and modern with a slowly shifting violet, pink and cyan gradient behind the chat, glass menus, soft synth blips. |
| <img src="themes/skin-deck/preview.png" width="220"> | **Skin Deck** · dark | A 2001 media-player skin: brushed metal, green LCD text, a bouncing spectrum analyser under the chat, chiptune ring with a kick drum. |

The previews are drawings of the layout in each theme's colours, not screenshots.

## Installing

Easiest way, inside Yapfast:

1. **Settings → Themes → Add from URL**
2. Paste the link to one theme folder, e.g.
   `https://github.com/kvmca/dialup-hearts/tree/main/themes/mascara-rain`
3. **Find theme**, look at the review, then **Try 30 s** or **Install**.

Or from a terminal, after cloning:

```powershell
yapfast theme install .\themes\mascara-rain
```

(If Yapfast is running while you install from a terminal, quit it fully —
tray icon included — and start it again so the new theme shows up.)

Then **Settings → Themes → Installed → Apply**.

### Sounds

Notification sounds (message, mention, join, ringtone…) switch over as soon as
you apply a theme. The interface sounds (hover, clicks, menus, toggles, send)
are **off by default** in Yapfast — turn them on under
**Settings → Themes → Applied theme → Sounds**.

### If something looks wrong

`Ctrl + Shift + T` turns the theme off immediately. The moving themes
respect **Reduce motion** and **Performance → Light**.

## Rough cost

From `yapfast theme check`. "Idle" is CPU while you're not touching the
window, in the default Balanced mode.

| Theme | Idle (Balanced) | Memory |
|---|---|---|
| AMOLED, Old Blurple '16, Mono Press, System24 | none, they're still | ~2–4 MB |
| Green Room, Midnight, Tokyo Night | close to none | ~2–3 MB |
| ClearVision, SoftX, T1, Soft Aluminium | close to none | ~10 MB |
| Aqua Disc, Fresh Yap, Frosted Glass | ~0.01 core | ~12–15 MB |
| Skin Deck, Neon Drive | ~0.02–0.03 core | ~4–10 MB |
| Mascara Rain | ~0.06 core | ~16 MB |
| Glitter Pager | ~0.14 core | ~4 MB |
| Scene Kid Checkers | ~0.16 core | ~2 MB |

## Building / changing them

Everything in `themes/` is generated by one script: the pictures and icons
are drawn in code, the ringtones and most chimes are synthesised, and the rest
are cut, pitched and layered from Kenney's CC0 packs.

```powershell
pip install numpy pillow soundfile
python tools/build.py --kenney path\to\kenney-audio --owner kvmca
python tools/contact.py
yapfast theme check .\themes\mascara-rain
```

`--kenney` is a folder with these packs unzipped in it (any layout):
Interface Sounds, UI Audio, Digital Audio, Impact Sounds, Casino Audio,
Music Jingles, Sci-Fi Sounds, RPG Audio — all free on
[kenney.nl](https://kenney.nl/assets/category:Audio).
`--only a,b` rebuilds just those themes.

Want to see a change live? Quit Yapfast and run

```powershell
yapfast --theme-dev .\themes\mascara-rain
```

then rebuild with `--only mascara-rain`; Yapfast reloads it on save.

## Credits

- The BetterDiscord originals and their authors are listed above; their
  licences are in `tools/upstream/` and in each ported theme's `LICENSE`.
- Fonts: [DM Mono](https://github.com/googlefonts/dm-mono) and
  [Figtree](https://github.com/erikdkennedy/figtree), SIL Open Font License 1.1.
- Sound sources: [Kenney](https://kenney.nl), CC0 1.0, trimmed, re-pitched,
  reversed or layered.
- Ringtones and chimes are synthesised in `tools/build.py` — no samples.
- Pictures and icons: drawn by `tools/build.py`.

None of these are affiliated with or endorsed by Discord, Spotify, or the
authors of the themes they're based on.

## License

Theme files and the build script: MIT (see `LICENSE`). Sounds edited from
Kenney's packs stay CC0, fonts stay OFL, and the ported themes keep their
original authors' licence notices.

---

### Türkçe kısaca

Yapfast için 19 tema:

- **Emo / Y2K, hareketli arka planlı:** Mascara Rain, Glitter Pager, Aqua Disc,
  Scene Kid Checkers, Neon Drive.
- **BetterDiscord'un en çok indirilenleri, Yapfast'e uyarlanmış:** ClearVision,
  Frosted Glass, SoftX, midnight, system24, AMOLED-Cord, T1, Tokyo Night.
  Lisansları izin verdiği için uyarlandılar, yazarları yukarıda.
- **İlham alınmış:** Old Blurple '16 (DTM-16, 2016 görünümü), Green Room
  (Spotify Discord tarzı).
- **Benim:** Mono Press (siyah-beyaz), Soft Aluminium, Fresh Yap, Skin Deck.

Her temanın kendi sesleri var, çoğunun kendi ikonları ve fontu da var.

Kurmak için: **Ayarlar → Themes → Add from URL**, tema klasörünün linkini
yapıştır. Arayüz sesleri Yapfast'te varsayılan olarak kapalı;
**Themes → Applied theme → Sounds** kısmından açabilirsin.
Bir şey bozulursa `Ctrl + Shift + T`.
