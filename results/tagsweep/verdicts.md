# What bulbul:v4-pro does with each tag

64 tag syntaxes, two base lines (Hindi and English), one voice per line, the same settings
for tagged and untagged renders. Audio compared against six untagged takes of the same line
with a permutation test on length, pitch, pitch spread and a 24-band log-mel vector.

| tag | group | verdict | evidence |
| --- | --- | --- | --- |
| `&lt;cough&gt;` | angle-bracket sound | applied | hi1 +1.04s, en1 p=0.005 |
| `&lt;laugh&gt;` | angle-bracket sound | applied | hi1 +1.52s, en1 p=0.005 |
| `&lt;sigh&gt;` | angle-bracket sound | applied | hi1 +1.76s, en1 p=0.003 |
| `[Laugh]` | case variant | applied | hi1 +0.56s, en1 +2.08s |
| `[Sigh]` | case variant | applied | hi1 +0.88s, en1 +1.68s |
| `[laugh]` | case variant | applied | hi1 +1.28s, en1 +1.28s |
| `angry` | documented emotion | applied | hi1 p=0.000, en1 p=0.003 |
| `confused` | documented emotion | applied | hi1 p=0.022, en1 p=0.002 |
| `fear` | documented emotion | applied | hi1 p=0.007, en1 p=0.001 |
| `lust` | documented emotion | applied | hi1 p=0.050, en1 p=0.009 |
| `shout` | documented emotion | applied | hi1 p=0.001, en1 p=0.002 |
| `whisper` | documented emotion | applied | hi1 p=0.001, en1 p=0.001 |
| `[COUGH]` | documented sound | applied | hi1 +1.12s, en1 p=0.005 |
| `[CRY]` | documented sound | applied | hi1 +1.36s, en1 p=0.003 |
| `[LAUGH]` | documented sound | applied | hi1 +1.68s, en1 p=0.001 |
| `[SIGH]` | documented sound | applied | hi1 +1.84s, en1 p=0.003 |
| `[crying]` | other-vendor sound | applied, remapped with a warning | 'crying' tag was resolved to '[CRY]'; hi1 +1.60s, en1 +1.60s |
| `[giggle]` | other-vendor sound | applied, remapped with a warning | 'giggle' tag was resolved to '[LAUGH]'; hi1 +1.12s, en1 p=0.003 |
| `[laughs]` | other-vendor sound | applied, remapped with a warning | 'laughs' tag was resolved to '[LAUGH]'; hi1 +1.20s, en1 p=0.003 |
| `[sighs]` | other-vendor sound | applied, remapped with a warning | 'sighs' tag was resolved to '[SIGH]'; hi1 +0.40s, en1 p=0.001 |
| `(laughs)` | parenthetical | applied, remapped with a warning | 'laughs' tag was resolved to '[LAUGH]'; hi1 +1.60s, en1 p=0.003 |
| `(sighs)` | parenthetical | applied, remapped with a warning | 'sighs' tag was resolved to '[SIGH]'; hi1 +0.56s, en1 +0.88s |
| `&lt;excited&gt;` | undocumented emotion | remapped with a warning, no audible change | 'excited' tag was resolved to '<happy>'; hi1 -0.56s, en1 p=0.054 |
| `&lt;HAPPY&gt;` | case variant | silently ignored | hi1 -0.48s, en1 p=0.014 |
| `&lt;Happy&gt;` | case variant | silently ignored | hi1 -0.40s, en1 p=0.216 |
| `happy` | documented emotion | silently ignored | hi1 p=0.103, en1 p=0.059 |
| `sad` | documented emotion | silently ignored | hi1 p=0.021, en1 p=0.060 |
| `[HAPPY]` | other syntax | silently ignored | hi1 +0.64s, en1 p=0.071 |
| `[happy]` | other syntax | silently ignored | hi1 -0.16s, en1 p=0.105 |
| `{happy}` | other syntax | silently ignored | hi1 -0.40s, en1 p=0.804 |
| `&lt;chuckle&gt;` | angle-bracket sound | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +2.32s, en1 +2.32s |
| `&lt;gasp&gt;` | angle-bracket sound | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +2.72s, en1 +3.44s |
| `&lt;yawn&gt;` | angle-bracket sound | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +3.84s, en1 +3.28s |
| `&lt;emotion=happy&gt;` | other syntax | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +3.76s, en1 +5.52s |
| `&lt;happy intensity&gt;` | other syntax | spoken aloud | hi1: markup read out loud; en1: markup read out loud; '<happy' was resolved to '<happy>'; Some of the audio could not be quality-checked, so it may contain mistakes; hi1 +2.56s, en1 +3.20s |
| `[emotion: happy]` | other syntax | spoken aloud | en1: tag word heard: emotion; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +0.80s, en1 +1.68s |
| `[breathing]` | other-vendor sound | spoken aloud | hi1: tag word heard: ब्रीदिंग; en1: tag word heard: breathing; hi1 +3.20s, en1 -0.40s |
| `[chuckles]` | other-vendor sound | spoken aloud | en1: tag word heard: chuckles; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +0.72s, en1 +0.88s |
| `[clears throat]` | other-vendor sound | spoken aloud | en1: tag word heard: clears; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +0.80s, en1 +1.12s |
| `[gasp]` | other-vendor sound | spoken aloud | en1: tag word heard: gasp; transcript shows an extra word ('Gulp') where the tag sat; hi1 +0.72s, en1 +0.56s |
| `[screams]` | other-vendor sound | spoken aloud | hi1: tag word heard: स्क्रीम्स; en1: tag word heard: screams; hi1 +0.48s, en1 +1.04s |
| `[sniffles]` | other-vendor sound | spoken aloud | hi1: tag word heard: स्निफल्स; en1: tag word heard: sniffls; hi1 +0.48s, en1 +0.80s |
| `[whispers]` | other-vendor sound | spoken aloud | hi1: tag word heard: विस्पर्स; en1: tag word heard: whispers; hi1 +0.72s, en1 +1.52s |
| `[yawns]` | other-vendor sound | spoken aloud | en1: tag word heard: yawns; hi1 +0.80s, en1 +0.72s |
| `(whispering)` | parenthetical | spoken aloud | hi1: tag word heard: विस्परिंग; en1: tag word heard: whispering; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +0.96s, en1 +0.08s |
| `&lt;amazon:emotion&gt;` | ssml | spoken aloud | hi1: markup read out loud; en1: markup read out loud; hi1 +9.44s, en1 +12.64s |
| `&lt;break 1s&gt;` | ssml | spoken aloud | hi1: markup read out loud; en1: markup read out loud; hi1 +5.60s, en1 +4.64s |
| `&lt;mstts:express-as&gt;` | ssml | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +10.16s, en1 +12.00s |
| `&lt;prosody slow&gt;` | ssml | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +5.76s, en1 +9.12s |
| `&lt;speak&gt;` | ssml | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +3.84s, en1 +5.44s |
| `&lt;amazed&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +3.44s, en1 +3.44s |
| `&lt;bored&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +2.08s, en1 +2.88s |
| `&lt;calm&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +1.92s, en1 +2.00s |
| `&lt;curious&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +3.20s, en1 +2.32s |
| `&lt;hopeful&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +2.48s, en1 +3.92s |
| `&lt;nervous&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +2.16s, en1 +3.68s |
| `&lt;relieved&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +3.12s, en1 +2.96s |
| `&lt;romantic&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +1.84s, en1 +2.88s |
| `&lt;sarcastic&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +1.60s, en1 +2.88s |
| `&lt;serious&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +1.52s, en1 +2.24s |
| `&lt;sleepy&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +2.48s, en1 +2.96s |
| `&lt;surprised&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +3.68s, en1 +3.04s |
| `&lt;tired&gt;` | undocumented emotion | spoken aloud | hi1: markup read out loud; en1: markup read out loud; Some of the audio could not be quality-checked, so it may contain mistakes.; hi1 +3.44s, en1 +2.96s |
| `&lt;emphasis&gt;` | ssml | unclear | English line 1.28 s longer and the transcript gains 'L. M.'; Hindi line unchanged; hi1 +0.16s, en1 +1.28s |
