# Fonts

The marker build leaves the UMD fonts and the PSP firmware fonts intact. No
font file is added or distributed. Record the source, version, licence, permitted
uses and modifications here before adding any graphics or subtitle font.

Use the stock half-width Latin glyphs. Measured advances range from 5 px in
details to 9 px in the credits. The same dialogue face handles narration and
speech, about 6.5 px per ASCII cell. The UTF-16 keyboard and system notices
use firmware rendering. See [measured windows](boxes.tsv) and the
[marker notes](re/marker.md). The exact PGF behind each face remains unproven.

The alphabet, digits, punctuation and repeated spaces are exercised in
`main_start.png` and `mode.png`. Use ASCII straight quotes. CP932 5c draws
a yen sign here. Use ＼ for a literal backslash and ＠ for a literal at sign.
In scenario fields write ， for a comma to keep the seven-argument grammar.
These substitutes take two cells. The pack defaults require wide Latin letters.
