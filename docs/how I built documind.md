# How I built DocuMind, a documentation assistant that shows its sources

By Mumpe Cydrone, December 2026

| Recall@5 | MRR | Test set |
| --- | --- | --- |
| **1.00**, up from 0.93 | **0.93**, up from 0.83 | **14 questions** over 4 HTTPX documents |

DocuMind answers plain English questions about your documentation and shows the passages behind each answer. This guide covers what I set out to do, how I built it, where it went wrong and what I took from it. The code is on [GitHub](https://github.com/Cydo73/Documind).

## The goal

Documentation search often fails for a simple reason. The reader and the writer use different words. You search for “prefix”, the page says “prepend”, and you leave thinking the feature does not exist.

I wanted a tool that could bridge that gap without asking anyone to take its word for it. It had to:

- accept Markdown, PDF and HTML files
- find passages by meaning, not only exact words
- cite the passages it used
- say so when the documents could not answer
- run on a laptop with 8 GB of RAM and no GPU

## The approach, and why

I used retrieval augmented generation, or RAG. The app first finds relevant passages, then asks a language model to answer from those passages only. It is an open book exam, with the book chosen by the user.

| Part | Choice | Why |
| --- | --- | --- |
| API | FastAPI | It gives an interactive test page at `/docs` with no extra work |
| Embeddings | FastEmbed, `bge-small-en-v1.5` | Small enough to run locally |
| Vector database | Qdrant in local mode | No separate server or container to run |
| Reranker | `ms-marco-MiniLM-L-6-v2` | Added later, after a real search miss |
| Answers | Google Gemini | A hosted model, so my laptop does not have to run one |

I built it in small layers and checked each one before adding the next. When something broke, this meant there were only a few places to look. I had Claude as a guide along the way and ran every step on my own machine.

## How to build it

### 1. Set up the environment

Start with 64 bit Python 3.12. This matters more than it sounds, as you will see below.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Put your API key in `.env` and add that file to `.gitignore` before your first commit.

### 2. Build the pipeline in order

1. **Extract.** Read each file and keep its headings or page numbers, so citations have somewhere to point.
2. **Chunk.** Cut sections into pieces of up to 1200 characters, with up to 200 characters of overlap.
3. **Embed and store.** Turn each chunk into numbers and save them in Qdrant.
4. **Search.** Test retrieval on its own before involving a language model.
5. **Answer.** Send the best passages to Gemini with strict instructions to cite them and invent nothing.

Start the app with `python -m uvicorn app.main:app`, then upload files at `http://127.0.0.1:8000/docs`.

### 3. Test behaviour

I wrote five tests covering chunking, the health check, unsupported files and refusal when nothing is retrieved. None of them calls Gemini, so they cost no quota.

### 4. Measure retrieval

I wrote questions, and for each one a phrase that should appear in the correct passage. A short script sends them to `/search` and reports two numbers. **Recall@5** is how often the right passage lands in the top five. **MRR** rewards putting it near the top.

```powershell
python benchmarks/evaluate.py
```

## What went wrong, and how I fixed it

### The server command did not exist

PowerShell told me `uvicorn` was not recognised, even with the virtual environment active. The real problem sat one step earlier. The install had failed because pip could not find a suitable `onnxruntime` build, which FastEmbed depends on, so nothing was installed at all.

**Fix:** I rebuilt the environment with 64 bit Python 3.12.

### A one word reply took almost five minutes

My first question to `/query` seemed to hang. Search returned the right passage quickly, which pointed to the model call. A tiny script that only asked Gemini to say hello took **285.6 seconds**. With `gemini-3.5-flash-lite` it took **4.9 seconds**.

**Fix:** I switched models. I never confirmed why the first one was so slow on my setup.

### The right answer ranked eighth

On my first six questions, one failed: how to add the same URL prefix to every request. The documentation says `base_url` lets you *prepend* a URL.

My first idea was that the chunks were too large. That was wrong. The passage was already a small chunk on its own, identical at 800 and 1200 characters. It ranked 8th, just outside the five passages the app used.

**Fix:** I fetched 20 candidates and let a reranker, which reads the question and passage together, reorder them. The passage moved to 1st.

One good result was not enough, so I expanded to 14 questions and ran them with and without reranking.

| Setup | Recall@5 | MRR |
| --- | --- | --- |
| Vector search only | 0.93 | 0.83 |
| With reranking | 1.00 | 0.93 |

### The push to GitHub failed

I had run the example command with `YOUR_USERNAME` still in it, so Git saved an address that did not exist. My new repository also had its own first commit, which did not match my local history.

**Fix:** I corrected the address with `git remote set-url`, confirmed `.env` had never been committed, then replaced the placeholder commit with `git push --force-with-lease`. Forcing a push overwrites history, so only do it when you are sure there is nothing to lose.

## What I learned

**Find the first failure.** A missing command was really a failed install. A frozen app was really a slow model call.

**Test one part at a time.** Because search had its own endpoint, I could rule it out in seconds.

**Measure before you tune.** A demo with one friendly question would never have shown the miss.

**Check your theory against the evidence.** Changing chunk size sounded sensible. Looking at the actual chunk showed it would not help.

**Be precise about what a number means.** My scores describe retrieval on a small set of questions written with the answers in view. One of those questions prompted the change. They say nothing yet about how accurate the generated answers are.

## What comes next

- Check generated answers against their cited passages
- Write more questions without looking at the documents first
- Follow my own setup steps on a fresh clone
- Measure how much time reranking adds
- Add login and rate limiting before any public demo
