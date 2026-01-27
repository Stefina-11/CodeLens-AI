import sys
import json
from codelens_ai.core.metrics_analyzer import MetricsAnalyzer

def main():
    if len(sys.argv) > 1:
        path = sys.argv[1]
        with open(path, "r", encoding="utf-8") as f:
            code = f.read()
    else:
        code = sys.stdin.read()
    analyzer = MetricsAnalyzer(code)
    results = analyzer.analyze()
    print(json.dumps(results))

if __name__ == "__main__":
    main()
