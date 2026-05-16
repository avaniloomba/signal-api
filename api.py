from flask import Flask, request, jsonify, make_response
import threading
import uuid
import sys
sys.path.insert(0, '/Users/avaniloomba/signal')

app = Flask(__name__)

def add_cors(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

@app.after_request
def after_request(response):
    return add_cors(response)

jobs = {}

def run_job(job_id, business_input):
    try:
        from main import run_signal
        result = run_signal(business_input)
        jobs[job_id] = {'status': 'done', 'result': str(result)}
    except Exception as e:
        jobs[job_id] = {'status': 'error', 'result': str(e)}

@app.route('/analyse', methods=['POST', 'OPTIONS'])
def analyse():
    if request.method == 'OPTIONS':
        return make_response('', 204)
    data = request.get_json()
    business_input = data.get('business_input', '')
    if not business_input:
        return jsonify({'error': 'No input'}), 400
    job_id = str(uuid.uuid4())
    jobs[job_id] = {'status': 'running'}
    thread = threading.Thread(target=run_job, args=(job_id, business_input))
    thread.start()
    return jsonify({'job_id': job_id})

@app.route('/result/<job_id>', methods=['GET', 'OPTIONS'])
def result(job_id):
    if request.method == 'OPTIONS':
        return make_response('', 204)
    job = jobs.get(job_id)
    if not job:
        return jsonify({'error': 'Job not found'}), 404
    return jsonify(job)

if __name__ == '__main__':
    app.run(port=5001, debug=False)