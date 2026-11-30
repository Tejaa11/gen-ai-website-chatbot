# Cedar House Website Chatbot

A visitor assistant that answers questions about a fictional campus learning centre using its three included website pages.

## Run locally

Requires Python 3.9 or newer. From a terminal run the following commands.

```sh
git clone https://github.com/Tejaa11/gen-ai-website-chatbot.git
cd gen-ai-website-chatbot
python3 serve.py
```

Open [the chatbot](http://127.0.0.1:8762/) on the same computer. The app can answer from its included sources using only the Python standard library.

## Try these questions

- When is Cedar House open?
- How do I book a workshop?
- Is there colour printing?

## How it works

The app indexes titled sections of the included HTML sources. It ranks sections by weighted keyword overlap and returns the strongest match with a link to the exact heading. Questions without a sufficient match receive an insufficient-information response.

Select **Use local AI** to generate explanations with Ollama. Start Ollama and install the default model with `ollama pull qwen2.5:3b`. To choose another installed chat model, set `OLLAMA_MODEL` before starting the Python server. If Ollama is unavailable, the app displays a labeled source excerpt.

## Tests and AI use

Run `python3 -m unittest -v` in the repository directory to check retrieval, citations and offline behaviour. Codex assisted with developing the implementation, writing the example material and testing the chatbot.
