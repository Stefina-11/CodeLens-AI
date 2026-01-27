from app.analysis.static_analyzer import analyze_code

def test_unused_variable():
    code = "def f():\n    x = 1\n    return 2\n"
    issues = analyze_code(code)
    assert any(i["type"] == "Unused Variable" for i in issues)

def test_infinite_loop():
    code = "while True:\n    pass\n"
    issues = analyze_code(code)
    assert any(i["type"] == "Infinite Loop" for i in issues)

def test_bare_except_and_mutable_default_and_compare_none():
    code = "def f(x=[]):\n    try:\n        pass\n    except:\n        pass\n    if x == None:\n        return\n"
    issues = analyze_code(code)
    types = {i["type"] for i in issues}
    assert "Bare Except" in types
    assert "Mutable Default Argument" in types
    assert "Comparison to None" in types
    # ensure suggested fixes exist for these types
    fixes = {i["type"]: i.get("fixed_code") for i in issues}
    assert fixes.get("Bare Except") is not None
    assert fixes.get("Mutable Default Argument") is not None
    assert fixes.get("Comparison to None") is not None

def test_java_off_by_one_fix():
    code = "public class A { public static void main(String[] args) { int[] numbers = {1,2,3}; for (int i = 0; i <= numbers.length; i++) { System.out.println(numbers[i]); } } }"
    issues = analyze_code(code, language="java")
    assert any(i["type"] == "Potential Off-by-one" and i.get("fixed_code") for i in issues)

def test_python_syntax_suggestion():
    code = "def f()\n    pass\n"
    issues = analyze_code(code, language="python")
    assert any(i["type"] == "Syntax Error" and i.get("fixed_code") for i in issues)

def test_js_off_by_one_fix():
    code = "function f(){ const arr = [1,2,3]; for (let i = 0; i <= arr.length; i++) { console.log(arr[i]); } }"
    issues = analyze_code(code, language="javascript")
    assert any(i["type"] == "Potential Off-by-one" and i.get("fixed_code") for i in issues)

def test_go_off_by_one_fix():
    code = "package main\nfunc main(){ nums := []int{1,2,3}; for i := 0; i <= len(nums); i++ { println(nums[i]) } }"
    issues = analyze_code(code, language="go")
    assert any(i["type"] == "Potential Off-by-one" and i.get("fixed_code") for i in issues)

def test_rust_off_by_one_fix():
    code = "fn main(){ let v = vec![1,2,3]; for i in 0..=v.len() { println!(\"{}\", v[i]); } }"
    issues = analyze_code(code, language="rust")
    assert any(i["type"] == "Potential Off-by-one" and i.get("fixed_code") for i in issues)

def test_cpp_off_by_one_fix():
    code = "#include <vector>\nint main(){ std::vector<int> v{1,2,3}; for (int i=0;i<=v.size();i++){ auto x = v[i]; } }"
    issues = analyze_code(code, language="cpp")
    assert any(i["type"] == "Potential Off-by-one" and i.get("fixed_code") for i in issues)
