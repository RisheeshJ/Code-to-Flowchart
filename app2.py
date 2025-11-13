#this is working fine-finalised
import gradio as gr
import base64
import webbrowser
import re
from langchain_ollama import ChatOllama

# =====================
# CONFIG
# =====================
model_name = "gemma3:27b"  # Change to your installed model
llm = ChatOllama(model=model_name, temperature=0.3)

# Store the current SVG URL and mermaid code globally
current_svg_url = ""
current_mermaid_code = ""

def clean_mermaid_code(mermaid_code: str) -> str:
    """
    Clean and validate Mermaid code to ensure it's properly formatted
    """
    lines = mermaid_code.strip().split('\n')
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Remove any markdown code fence markers
        if line.startswith('```'):
            continue
            
        # Fix common syntax issues
        # Ensure proper node format: ID[text] or ID([text]) or ID{{text}}
        line = re.sub(r'([A-Z])\s*\[([^\]]+)\]', r'\1[\2]', line)
        
        cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines)

def generate_mermaid_code(user_code: str) -> str:
    """
    Generate Mermaid flowchart code from user's code using Ollama
    """
    prompt = f"""You are a flowchart generator. Convert the given code into a Mermaid flowchart diagram.

STRICT OUTPUT FORMAT - Follow this EXACTLY:

```mermaid
graph TD
    A([Start])
    B[Step description]
    C[Another step]
    D([End])
    
    A --> B
    B --> C
    C --> D
```

RULES:
1. First line: graph TD
2. Node format: ID[Description] where ID is a single letter (A, B, C, etc.)
3. Start/End nodes: ID([Description])
4. Process nodes: ID[Description]
5. Decision nodes: ID{{{{Decision?}}}}
6. Connections: ID1 --> ID2
7. Labeled connections: ID1 -->|Label| ID2
8. Keep descriptions SHORT (max 50 characters)
9. Use simple, clear language
10. NO special characters in node IDs (only A-Z)

EXAMPLE for "x = 5; print(x)":
```mermaid
graph TD
    A([Start])
    B[Assign x = 5]
    C[Print x]
    D([End])
    
    A --> B
    B --> C
    C --> D
```

Now convert this code into a Mermaid flowchart:

{user_code}

Remember: Output ONLY the mermaid code block with proper syntax!"""
    
    try:
        result = llm.invoke(prompt).content.strip()
        
        # Extract mermaid code from markdown block
        if "```mermaid" in result:
            start = result.find("```mermaid") + 10
            end = result.find("```", start)
            if end != -1:
                result = result[start:end].strip()
        elif "```" in result:
            # Handle case where it's just in a code block
            start = result.find("```") + 3
            end = result.find("```", start)
            if end != -1:
                result = result[start:end].strip()
        
        # Clean the mermaid code
        result = clean_mermaid_code(result)
        
        # Ensure it starts with graph TD
        if not result.startswith("graph TD"):
            result = "graph TD\n" + result
        
        # Validate basic structure
        if not any(line.strip().startswith(chr(65 + i)) for i in range(26) for line in result.split('\n')):
            # If no valid nodes found, create a simple default
            return create_simple_flowchart(user_code)
        
        return result
    except Exception as e:
        print(f"Error in generate_mermaid_code: {str(e)}")
        return create_simple_flowchart(user_code)

def create_simple_flowchart(code: str) -> str:
    """
    Create a simple fallback flowchart when LLM fails
    """
    # Analyze code for basic structure
    lines = [line.strip() for line in code.split('\n') if line.strip()]
    
    flowchart = "graph TD\n"
    flowchart += "    A([Start])\n"
    
    # Add nodes for each significant line
    node_id = ord('B')
    for i, line in enumerate(lines[:5]):  # Limit to 5 lines for simplicity
        # Truncate long lines
        description = line[:50] + "..." if len(line) > 50 else line
        # Escape special characters
        description = description.replace('[', '(').replace(']', ')').replace('{', '(').replace('}', ')')
        flowchart += f"    {chr(node_id)}[{description}]\n"
        node_id += 1
    
    flowchart += f"    {chr(node_id)}([End])\n\n"
    
    # Add connections
    flowchart += "    A --> B\n"
    for i in range(len(lines[:5]) - 1):
        flowchart += f"    {chr(66 + i)} --> {chr(67 + i)}\n"
    flowchart += f"    {chr(65 + len(lines[:5]))} --> {chr(node_id)}\n"
    
    return flowchart

def mermaid_to_svg(mermaid_code: str) -> str:
    """
    Convert Mermaid code to SVG using mermaid.ink API
    """
    global current_svg_url
    
    try:
        # Create full mermaid diagram
        full_mermaid = f"```mermaid\n{mermaid_code}\n```"
        
        # Encode mermaid code to base64
        encoded = base64.urlsafe_b64encode(mermaid_code.encode('utf-8')).decode('utf-8')
        
        # Use mermaid.ink API to render
        current_svg_url = f"https://mermaid.ink/svg/{encoded}"
        
        # Return inside scrollable container with image
        return f'''
        <div style="overflow:auto; max-height:600px; border:1px solid #666;
                    border-radius:8px; padding:10px; background:#fafafa;">
            <img src="{current_svg_url}" alt="Flowchart" style="max-width:100%; display:block;" 
                 onerror="this.parentElement.innerHTML='<p style=color:red;padding:20px;>❌ Error loading flowchart. The generated Mermaid syntax may be invalid. Check the debug output below.</p>'">
        </div>
        '''
    except Exception as e:
        return f'<div style="color:red; padding:10px;">❌ Error creating SVG: {str(e)}</div>'

def process_input(user_code: str):
    """
    Full flow: user input → model → mermaid → rendered SVG
    """
    global current_mermaid_code
    
    if not user_code.strip():
        return "⚠️ Please enter some code.", "", "❌ No code provided"
    
    try:
        # Generate mermaid code
        status = "🔄 Generating Mermaid code..."
        mermaid_code = generate_mermaid_code(user_code)
        current_mermaid_code = mermaid_code
        
        # Convert to SVG
        status = "🔄 Rendering flowchart..."
        html_svg = mermaid_to_svg(mermaid_code)
        
        status = "✅ Flowchart generated successfully!"
        return html_svg, mermaid_code, status
    except Exception as e:
        error_msg = f"❌ Error: {str(e)}"
        return f'<div style="color:red; padding:10px;">{error_msg}</div>', "", error_msg

def open_in_browser():
    """
    Opens the SVG in the default browser
    """
    if current_svg_url:
        webbrowser.open(current_svg_url)
        return "✅ Opened in browser!"
    return "⚠️ Generate a flowchart first!"

# =====================
# GRADIO INTERFACE
# =====================
with gr.Blocks(theme=gr.themes.Soft(), title="Code2Flow") as demo:
    gr.Markdown("## 🧠 Code2Flow — Convert Code into Flowcharts")
    gr.Markdown("Uses Ollama (local LLM) for code analysis and Mermaid for flowchart visualization")
    
    with gr.Row():
        with gr.Column(scale=1):
            code_input = gr.Textbox(
                label="📝 Paste your code here:",
                placeholder="Example:\n\ndef greet(name):\n    if name:\n        print(f'Hello {name}')\n    else:\n        print('Hello World')\n\ngreet('Alice')",
                lines=12,
            )
            
            with gr.Row():
                generate_btn = gr.Button("🔁 Generate Flowchart", variant="primary", size="lg")
                open_btn = gr.Button("🌐 Open in Browser", variant="secondary")
            
            status_msg = gr.Textbox(label="Status", interactive=False)
            
            gr.Markdown("""
            ### 💡 Tips:
            - Works best with code that has clear logic flow
            - For simple code like `print('hello')`, the flowchart will be basic
            - Try code with if/else, loops, or functions for better results
            - Longer code (10-50 lines) produces more detailed flowcharts
            """)
    
        with gr.Column(scale=1):
            flow_output = gr.HTML(label="📊 Flowchart Output")
    
    with gr.Accordion("🔍 Generated Mermaid Code (for debugging)", open=False):
        mermaid_output = gr.Code(
            label="Debug: Raw Mermaid Code",
            language="markdown",
            lines=15
        )
    
    generate_btn.click(
        fn=process_input, 
        inputs=code_input, 
        outputs=[flow_output, mermaid_output, status_msg]
    )
    
    open_btn.click(
        fn=open_in_browser, 
        inputs=None, 
        outputs=status_msg
    )
    
    # Add example
    gr.Examples(
        examples=[
            ["print('Hello World')"],
            ["def factorial(n):\n    if n <= 1:\n        return 1\n    return n * factorial(n-1)"],
            ["x = int(input('Enter number: '))\nif x > 0:\n    print('Positive')\nelif x < 0:\n    print('Negative')\nelse:\n    print('Zero')"],
            ["for i in range(5):\n    if i % 2 == 0:\n        print(f'{i} is even')\n    else:\n        print(f'{i} is odd')"]
        ],
        inputs=code_input,
        label="📚 Try these examples:"
    )

if __name__ == "__main__":
    demo.launch(share=False, server_name="127.0.0.1")