# Native Magar recordings

Put one recording per word in this folder, named after the romanized word, for example `jhorle.mp3` or `nga.mp3`.

Then list it in the `AUDIO` map in `index.html`, keyed by the word's Devanagari spelling:

```js
const AUDIO={"झोर्ले":"audio/jhorle.mp3","ङा":"audio/nga.mp3"};
```

When a word has a recording, its speaker button plays the recording. Words without one fall back to the phone's computer voice, which reads the Devanagari with a Nepali or Hindi voice. That voice is only an approximation of Magar pronunciation.

Tips for recording: use a native Magar Dhut speaker, a quiet room, one clear word per file, and about half a second of silence at each end.
