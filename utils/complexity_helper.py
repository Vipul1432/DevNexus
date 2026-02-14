import re
import ast
import radon.complexity as radon_cc
import radon.raw as radon_raw
import radon.metrics as radon_metrics

def analyze_complexity(code, language):
    """
    Analyze code complexity based on language.
    Returns a dict with complexity metrics.
    """
    if not code or not code.strip():
        return {"error": "Empty code"}

    results = {
        "complexity": [],
        "raw": {"loc": 0, "lloc": 0, "sloc": 0},
        "maintainability": 0,
        "suggestions": []
    }

    try:
        if language == "Python":
            # Use Radon for Python
            results["complexity"] = radon_cc.cc_visit(code)
            raw_module = radon_raw.analyze(code)
            results["raw"] = {
                "loc": raw_module.loc,
                "lloc": raw_module.lloc,
                "sloc": raw_module.sloc
            }
            results["maintainability"] = radon_metrics.mi_visit(code, multi=True)
            
            # Generate suggestions
            results["suggestions"] = _generate_python_suggestions(results["complexity"], results["maintainability"])

        else:
            # Recursive/Regex based analysis for other languages
            complexity_score = _calculate_generic_complexity(code, language)
            loc = len(code.splitlines())
            
            # Mock structure to match Radon's output format broadly
            results["complexity"] = [{
                "name": "Overall Code",
                "complexity": complexity_score,
                "type": "block",
                "lineno": 1
            }]
            results["raw"] = {"loc": loc, "lloc": loc, "sloc": loc} # Approximate
            results["maintainability"] = max(0, 100 - (complexity_score * 2) - (loc / 20)) # Rough heuristic
            
            results["suggestions"] = _generate_generic_suggestions(complexity_score, loc, language)

        return results

    except Exception as e:
        return {"error": str(e)}

def _calculate_generic_complexity(code, language):
    """
    Estimate Cyclomatic Complexity using Regex for C-style languages.
    Counts branching keywords.
    """
    # Common keywords for C++, Java, JS, C#
    keywords = [
        r"\bif\b", r"\belse\b", r"\bfor\b", r"\bwhile\b", 
        r"\bcase\b", r"\bcatch\b", r"\&\&", r"\|\|", r"\?"
    ]
    
    score = 1 # Base complexity
    for pattern in keywords:
        score += len(re.findall(pattern, code))
        
    return score

def _generate_python_suggestions(complexity_blocks, mi_index):
    suggestions = []
    
    # Analyze complexity blocks
    for item in complexity_blocks:
        if hasattr(item, 'complexity') and item.complexity > 10:
            suggestions.append(f"⚠️ Function `{item.name}` has high complexity ({item.complexity}). Consider breaking it down.")
            
    # Analyze Maintainability Index
    if mi_index < 65:
        suggestions.append("🔴 Low Maintainability Index. Code is hard to maintain.")
        
    return suggestions

def _generate_generic_suggestions(complexity_score, loc, language):
    suggestions = []
    
    if complexity_score > 20:
         suggestions.append(f"⚠️ High estimated complexity ({complexity_score}). Consider refactoring into smaller functions.")
    
    if loc > 200:
        suggestions.append(f"⚠️ File is long ({loc} lines). Consider splitting modules.")
        
    if language == "JavaScript" and "var " in " ".join(suggestions): # Dummy check, better if we check code
         pass # Placeholder logic
         
    return suggestions
