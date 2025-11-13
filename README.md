🧠 Code2Flow
AI Code → Flowchart Generator (100% Offline)

Convert any code into clean, interactive Mermaid.js flowcharts using a local LLM via Ollama + LangChain.
Simple Gradio UI, fully offline, and privacy-safe.

🚀 Features

Works with any programming language

Offline inference using Ollama (no cloud, no API keys)

Generates professional Mermaid.js flowcharts

Auto-fixes Mermaid syntax

Interactive Gradio UI

One-click SVG preview via mermaid.ink

Safe fallback flowchart if LLM fails

🔧 Installation
ollama pull gemma3:27b
pip install gradio langchain-ollama
python app2.py

🖥️ Usage

Paste your code

Click Generate Flowchart

View the interactive diagram

(Optional) Open SVG in browser

📦 Tech Stack

Python

Gradio

LangChain + Ollama

Mermaid.js

📁 File

app2.py – complete app (LLM prompt, cleaning, SVG rendering, UI)
