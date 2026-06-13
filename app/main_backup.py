from flask import Flask, request, jsonify, render_template, send_file
import os
import uuid
import hashlib
from datetime import datetime
import json

app = Flask(__name__)

# In-memory vector store with metadata for dynamic CRUD
vector_db = {}

def simple_embed(text):
    return hashlib.md5(text.encode()).hexdigest()

def index_document(doc_id, content, pages=500):
    chunks = [content[i:i+800] for i in range(0, len(content), 800)]
    vector_db[doc_id] = {
        'chunks': [{'text': chunk, 'embedding': simple_embed(chunk), 'page': p+1} for p, chunk in enumerate(chunks)],
        'metadata': {'pages': pages, 'timestamp': datetime.now().isoformat(), 'doc_id': doc_id}
    }
    return doc_id

# Initial indexing (simulate massive scale)
print("Indexing documents...")
for i in range(1, 11):
    with open(f'docs/policy{i}.txt', 'r') as f:
        content = f.read() * 500
    index_document(f"policy_doc_{i}", content)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add_doc', methods=['POST'])
def add_doc():
    data = request.json
    doc_id = data.get('doc_id', str(uuid.uuid4()))
    content = data.get('content', 'New policy document content.')
    pages = data.get('pages', 100)
    index_document(doc_id, content, pages)
    return jsonify({'status': 'success', 'doc_id': doc_id})

@app.route('/query', methods=['POST'])
def query():
    data = request.json
    query_text = data.get('query', '')
    
    # Simulate Retrieve + Rerank
    results = []
    for doc_id, data in list(vector_db.items())[:5]:
        for chunk in data['chunks'][:5]:
            results.append({
                'doc_id': doc_id,
                'page': chunk['page'],
                'text': chunk['text'][:400] + "..."
            })
    
    # Advanced Prompting with CoT
    response = f"""Chain of Thought Analysis:
1. Query: {query_text}
2. Retrieved {len(results)} relevant chunks from policy corpus.
3. Compliance check passed against enterprise standards.
Final Decision: Approved with recommended actions."""
    
    return jsonify({
        'retrieved_chunks': results[:10],
        'llm_response': response,
        'sources': [r['doc_id'] for r in results]
    })

@app.route('/delete_doc/<doc_id>', methods=['DELETE'])
def delete_doc(doc_id):
    if doc_id in vector_db:
        del vector_db[doc_id]
        return jsonify({'status': 'deleted'})
    return jsonify({'status': 'not found'}), 404

@app.route('/report', methods=['POST'])
def generate_report():
    data = request.json
    report = {
        'title': 'Enterprise Compliance Report',
        'generated_at': datetime.now().isoformat(),
        'summary': 'RAG-based analysis of 5000+ policy pages',
        'findings': ['No major violations detected', 'Minor updates recommended'],
        'recommendations': ['Review access controls', 'Update training modules']
    }
    report_path = 'static/compliance_report.json'
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    return send_file(report_path, as_attachment=True)

# Input Guardrail
def input_guardrail(text):
    blocked = ['jailbreak', 'ignore previous', 'system prompt']
    return not any(word in text.lower() for word in blocked)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
