import os
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from api_aggregator import APIAggregator
from nlp_engine import NLPEngine

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(PROJECT_DIR, 'templates')
STATIC_DIR = os.path.join(PROJECT_DIR, 'public', 'static')
BENCHMARK_DATASETS = {
    "real_benchmark_500": {
        "path": os.path.join(
            PROJECT_DIR, "misspelled-words", "real_benchmark_500.csv"
        ),
        "file": "misspelled-words/real_benchmark_500.csv",
        "name": "Real spelling errors (500 pairs)",
    },
    "benchmark_500": {
        "path": os.path.join(PROJECT_DIR, "benchmark_500.csv"),
        "file": "benchmark_500.csv",
        "name": "Original mixed benchmark (730 rows)",
    },
}

app = Flask(
    __name__,
    template_folder=TEMPLATE_DIR,
    static_folder=STATIC_DIR,
)
CORS(app)

# Initialize engines on startup
nlp_engine = NLPEngine()
aggregator = APIAggregator(nlp_engine)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/check-text', methods=['POST'])
def check_text():
    data = request.get_json() or {}
    text = data.get('text', '')
    results = aggregator.process_text(text)
    return jsonify(results)

@app.route('/api/autocomplete', methods=['GET', 'POST'])
def autocomplete():
    if request.method == 'POST':
        data = request.get_json() or {}
        prefix = data.get('prefix', '')
    else:
        prefix = request.args.get('prefix', '')
        
    completions = nlp_engine.autocomplete(prefix)
    return jsonify({"prefix": prefix, "completions": completions})

@app.route('/api/diagnostics', methods=['GET'])
def diagnostics():
    return jsonify({
        "corpus_source": nlp_engine.corpus_source,
        "corpus_tokens": nlp_engine.total_words,
        "vocabulary_words": len(nlp_engine.vocabulary),
        "soundex_keys": len(nlp_engine.soundex_to_words),
    })

@app.route('/api/evaluate', methods=['POST'])
def evaluate():
    data = request.get_json(silent=True)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return jsonify({"error": "Benchmark request must be a JSON object"}), 400

    dataset_id = data.get("dataset", "real_benchmark_500")
    if not isinstance(dataset_id, str) or dataset_id not in BENCHMARK_DATASETS:
        return jsonify({"error": "Unsupported benchmark dataset"}), 400

    dataset = BENCHMARK_DATASETS[dataset_id]
    benchmark_path = dataset["path"]
    if not os.path.isfile(benchmark_path):
        return jsonify({"error": f"{dataset['file']} dataset not found"}), 404

    context_benchmark_path = os.path.join(PROJECT_DIR, 'benchmark_context.csv')
    if not os.path.exists(context_benchmark_path):
        return jsonify({"error": "benchmark_context.csv dataset not found"}), 404
        
    try:
        metrics = nlp_engine.evaluate_benchmark(benchmark_path)
        metrics["context_benchmark"] = aggregator.evaluate_context_benchmark(
            context_benchmark_path
        )
        metrics["benchmark_name"] = dataset["name"]
        metrics["benchmark_file"] = dataset["file"]
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    return jsonify(metrics)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)