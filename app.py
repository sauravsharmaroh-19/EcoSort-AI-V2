"""EcoSort AI Flask application."""
import csv
import io
import os
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from categories import CATEGORIES
from classifier import InvalidImage, ModelUnavailable, WasteClassifier, decode_image, MAX_BYTES
from storage import History
from analytics import evaluation_summary

BASE = Path(__file__).resolve().parent


def create_app(config=None, classifier=None):
    app = Flask(__name__)
    app.config.from_mapping(MAX_CONTENT_LENGTH=MAX_BYTES+1024*1024,
                            MODEL_DIR=BASE/'models', DATABASE=BASE/'data'/'history.sqlite3')
    if config:
        app.config.update(config)
    engine = classifier if classifier is not None else WasteClassifier(app.config['MODEL_DIR'])
    history = History(app.config['DATABASE'])

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Permissions-Policy'] = 'camera=(self), microphone=()'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Content-Security-Policy'] = "default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        if request.path.startswith('/api/'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.get('/')
    def index():
        return render_template('index.html', categories=CATEGORIES)

    @app.get('/api/status')
    def status():
        return jsonify(engine.status())

    @app.post('/api/classify')
    def classify():
        uploaded = request.files.get('image')
        if uploaded is None:
            return jsonify(error='Select an image first.'), 400
        try:
            image = decode_image(uploaded.stream.read(MAX_BYTES+1))
            prediction = engine.classify(image)
            history.add(prediction)
            return jsonify(result=prediction, category=CATEGORIES[prediction['label']])
        except InvalidImage as exc:
            return jsonify(error=str(exc)), 400
        except ModelUnavailable as exc:
            return jsonify(error=str(exc)), 503
        except Exception:
            app.logger.exception('Classification failed')
            return jsonify(error='Unable to complete scan. Please try again.'), 500

    @app.get('/api/history')
    def scans():
        return jsonify(scans=history.list(), stats=history.stats())

    @app.get('/api/analytics')
    def analytics():
        return jsonify(stats=history.stats(), daily=history.daily_counts(), evaluation=evaluation_summary(app.config['MODEL_DIR']))

    @app.get('/api/history/export')
    def export_history():
        # Limit cells to known strings and numeric values. No uploaded filenames are stored.
        def stream_csv():
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Scan ID', 'Predicted material', 'Confidence (%)', 'Review status', 'Time (UTC)'])
            yield '\ufeff' + output.getvalue()
            for row in history.iter_export():
                output.seek(0)
                output.truncate(0)
                label = CATEGORIES.get(row['label'], {}).get('name', 'Unknown')
                writer.writerow([row['id'], label, row['confidence'], 'Needs review' if row['uncertain'] else 'Classified', row['created_at']])
                yield output.getvalue()
        return Response(stream_csv(), content_type='text/csv; charset=utf-8',
                        headers={'Content-Disposition': 'attachment; filename=ecosort_scan_history.csv'})

    @app.post('/api/history/clear')
    def clear_history():
        # Require a same-origin JSON fetch; reject HTML cross-site form submission.
        if not request.is_json or request.get_json(silent=True) != {'confirm': True}:
            return jsonify(error='Confirmation is required.'), 400
        history.clear()
        return jsonify(ok=True)

    @app.errorhandler(RequestEntityTooLarge)
    def oversized(_):
        return jsonify(error='Image is too large. Maximum file size is 8 MB.'), 413

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', '5000')), debug=False)
