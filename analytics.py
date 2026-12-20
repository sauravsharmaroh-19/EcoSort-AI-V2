"""Compute evaluation metrics from the trained model's existing metadata."""
import json
from pathlib import Path
from categories import LABELS


def evaluation_summary(model_dir):
    meta_path = Path(model_dir) / 'metadata.json'
    if not meta_path.is_file():
        return {'available': False, 'message': 'Train a model to generate evaluation metrics.'}
    try:
        meta = json.loads(meta_path.read_text(encoding='utf-8'))
        labels = meta['labels']
        matrix = meta['confusion_matrix']
        n = len(LABELS)
        if not isinstance(labels, list) or sorted(labels) != LABELS or len(labels) != n:
            raise ValueError('Unexpected labels')
        if not isinstance(matrix, list) or len(matrix) != n or any(not isinstance(row, list) or len(row) != n or any(type(v) is not int or v < 0 for v in row) for row in matrix):
            raise ValueError('Invalid confusion matrix')
        total = sum(sum(row) for row in matrix)
        if not total:
            raise ValueError('Empty evaluation')
        split = meta.get('split_counts', {})
        if split.get('test', total) != total:
            raise ValueError('Metadata and test counts do not agree')
        def ratio(a, b):
            return a / b if b else 0.0
        def pct(x):
            return round(x * 100, 2)
        classes = []
        f1s = []
        correct = 0
        for i, label in enumerate(labels):
            tp = matrix[i][i]
            actual = sum(matrix[i])
            predicted = sum(row[i] for row in matrix)
            precision = ratio(tp, predicted)
            recall = ratio(tp, actual)
            f1 = ratio(2 * precision * recall, precision + recall)
            correct += tp
            f1s.append(f1)
            classes.append({'label': label, 'precision': pct(precision), 'recall': pct(recall), 'f1': pct(f1), 'support': actual})
        return {'available': True, 'labels': labels, 'matrix': matrix, 'classes': classes,
                'test_images': total, 'correct': correct, 'accuracy': pct(correct/total),
                'macro_f1': pct(sum(f1s)/n)}
    except (OSError, ValueError, TypeError, KeyError):
        return {'available': False, 'message': 'Evaluation metadata could not be read. Check the existing trained model files.'}
