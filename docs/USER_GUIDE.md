# User guide

For anyone using Explorer on their own computer. No programming needed for the app. Terms are explained as they appear.

## What it does

Explorer searches interview transcripts and always shows the exact words, who said them and a link to the recording. It can also ask an AI to answer a question from those words, and code passages (mark which ones mention a topic, using a fixed list of definitions called a codebook). Everything runs on your computer. Nothing leaves it unless you connect an outside AI yourself.

## Getting it running

1. Install Python 3.11 or later: from [python.org](https://www.python.org/downloads/) on Windows or macOS; on Ubuntu, `sudo apt install python3 python3-venv`.
2. Get the project folder (a download or a copy from your instructor).
3. Open it:
   - Windows: double-click `Start Explorer.cmd`.
   - Ubuntu or macOS: open a terminal in the folder and run `./"Start Explorer.sh"`.
4. The first time, it sets itself up and downloads the transcripts. This needs the internet once and took 20 seconds on a fast computer. After that it works offline.
5. Your browser opens the app. To stop it, close the black terminal window (or press Ctrl+C in it).

For AI answers, also install [Ollama](https://ollama.com/download), a free program that runs AI models on your own computer, then run `ollama pull qwen3:14b`. That model needs a graphics card with about 16 GB of memory. Search works without any AI.

## The three ways to work

| Mode | Use it to | What you get |
|---|---|---|
| Find evidence | Look for passages on a topic | Passages, best match first, with the turns around them |
| Ask and summarize | Get a short answer to a question | Claims, each with the exact quoted words. Claims that go beyond the words are flagged |
| Systematic analysis | Count how often a topic comes up | Counts out of every eligible passage, each count opening the passages behind it |

Only Systematic analysis gives counts. An AI answer is a starting point for reading, never a finding by itself.

## Searching well

- Plain words work: `mentor graduate school`.
- Put a phrase in "quotation marks" to require those words together.
- Short questions work as well as keywords. The app shows which words it actually searched for.
- If a search misses, try the words the speaker would have used. Search by meaning, an optional add-on, can help (README, "Try it").

## Quoting and citing

Copy a quote with the app's copy button: it copies the exact words, the speaker and the passage ID (a label such as `ohcp:marvinwolfgang:t0012` that never changes). Before you publish a quote, check it against the recording: transcripts contain mishearings. Cite the speaker, the interview, its year, the Oral History of Criminology Project, the link, and the licence (CC BY-NC-SA 4.0).

## What to be careful about

- Some speaker labels are in doubt. The app marks them, and Ask never uses them as evidence.
- AI coding marks topics as present too often (KNOWN_ISSUES.md). Treat AI counts as "not yet validated" until people have checked them.
- An outside AI sends your question and the passages it found to that service, which may charge you. The app asks you to agree before it connects and never switches to one on its own.

## Running a class

See the [class guide](CLASS_GUIDE.md) and the [teaching materials](teaching/README.md).

## Something went wrong

| Message | What to do |
|---|---|
| "Python 3.11 or later is needed" | Install Python (step 1), then open the launcher again |
| "Something is already running at …" | The app is already open: go to that address, or close the other window |
| Ask says the model is not available | Start Ollama, then run `ollama pull qwen3:14b` |
| Answers are very slow | The model may be running on the processor instead of the graphics card. In a terminal, `ollama ps` should say `100% GPU` |
