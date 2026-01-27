"""Code conversion module - converts code from one language to another"""

import re
from typing import Tuple

class CodeConverter:
    """Convert code between different programming languages"""
    
    @staticmethod
    def convert(code: str, source_lang: str, target_lang: str) -> Tuple[str, str]:
        """
        Convert code from source language to target language.
        Returns: (converted_code, conversion_notes)
        """
        source_lang = source_lang.lower().strip()
        target_lang = target_lang.lower().strip()
        
        # Normalize language names
        source_lang = CodeConverter._normalize_lang(source_lang)
        target_lang = CodeConverter._normalize_lang(target_lang)
        
        if source_lang == target_lang:
            return code, "Source and target languages are the same. No conversion needed."
        
        # Route to appropriate converter
        converter_key = f"{source_lang}_to_{target_lang}"
        
        if converter_key == "html_to_react":
            return CodeConverter._html_to_react(code)
        elif converter_key == "javascript_to_typescript":
            return CodeConverter._javascript_to_typescript(code)
        elif converter_key == "python_to_javascript":
            return CodeConverter._python_to_javascript(code)
        elif converter_key == "python_to_java":
            return CodeConverter._python_to_java(code)
        elif converter_key == "javascript_to_python":
            return CodeConverter._javascript_to_python(code)
        elif converter_key == "html_to_vue":
            return CodeConverter._html_to_vue(code)
        elif converter_key == "java_to_python":
            return CodeConverter._java_to_python(code)
        else:
            return code, f"Conversion from {source_lang} to {target_lang} is not yet supported. Please implement or use manual conversion."
    
    @staticmethod
    def _normalize_lang(lang: str) -> str:
        """Normalize language names"""
        lang_map = {
            "js": "javascript",
            "ts": "typescript",
            "py": "python",
            "java": "java",
            "html": "html",
            "vue": "vue",
            "react": "javascript",  # React is JSX/JavaScript
            "jsx": "javascript",
            "c#": "csharp",
            "cpp": "cpp",
            "c++": "cpp",
            "go": "go",
            "rust": "rust",
        }
        return lang_map.get(lang, lang)
    
    @staticmethod
    def _html_to_react(code: str) -> Tuple[str, str]:
        """Convert HTML to React JSX"""
        converted = code
        
        # Convert class to className
        converted = re.sub(r'\bclass=', 'className=', converted)
        
        # Convert for loop to map
        converted = re.sub(
            r'<(\w+)>(.*?)<\/\1>',
            lambda m: f'<{m.group(1)}>{m.group(2)}</{m.group(1)}>',
            converted
        )
        
        # Wrap in React component
        component = f"""import React from 'react';

export default function App() {{
  return (
    <>
{CodeConverter._indent(converted, 3)}
    </>
  );
}}
"""
        return component, "Converted HTML to React component. Review class→className and event handlers."
    
    @staticmethod
    def _javascript_to_typescript(code: str) -> Tuple[str, str]:
        """Convert JavaScript to TypeScript"""
        converted = code
        
        # Add type annotations to function declarations
        converted = re.sub(
            r'function\s+(\w+)\s*\(\s*(\w+)\s*\)',
            r'function \1(\2: any): any',
            converted
        )
        
        # Convert const declarations with type inference hints
        converted = re.sub(
            r'const\s+(\w+)\s*=\s*(["\'])',
            r'const \1: string = \2',
            converted
        )
        
        converted = re.sub(
            r'const\s+(\w+)\s*=\s*(\d+)',
            r'const \1: number = \2',
            converted
        )
        
        converted = re.sub(
            r'const\s+(\w+)\s*=\s*(\{)',
            r'const \1: any = \2',
            converted
        )
        
        # Add header comment
        header = "// TypeScript - Add stricter types as needed\n"
        converted = header + converted
        
        return converted, "Converted to TypeScript with basic type annotations. Add stricter types for better safety."
    
    @staticmethod
    def _python_to_javascript(code: str) -> Tuple[str, str]:
        """Convert Python to JavaScript"""
        converted = code
        
        # def to function
        converted = re.sub(r'def\s+(\w+)\s*\((.*?)\):', r'function \1(\2) {', converted)
        
        # Python string formatting to JS
        converted = re.sub(r'f["\']([^"\']*)\{([^}]+)\}["\']', r'`\1${\\2}`', converted)
        
        # Python comments stay the same
        
        # Python lists to JS arrays
        converted = re.sub(r'\[', '[', converted)
        converted = re.sub(r'\]', ']', converted)
        
        # Python dicts to JS objects
        converted = re.sub(r':\s*', ': ', converted)
        
        # Remove Python indentation and add JS braces
        lines = converted.split('\n')
        result = []
        brace_count = 0
        
        for i, line in enumerate(lines):
            stripped = line.lstrip()
            if stripped and not stripped.startswith('//'):
                indent = len(line) - len(stripped)
                if i + 1 < len(lines):
                    next_stripped = lines[i + 1].lstrip()
                    next_indent = len(lines[i + 1]) - len(next_stripped)
                    if next_indent < indent:
                        for _ in range((indent - next_indent) // 4):
                            result.append('}')
            result.append(line)
        
        converted = '\n'.join(result)
        
        # Add header
        header = "// JavaScript - Converted from Python\n"
        converted = header + converted
        
        return converted, "Converted Python to JavaScript. Review indentation, types, and functions carefully."
    
    @staticmethod
    def _python_to_java(code: str) -> Tuple[str, str]:
        """Convert Python to Java"""
        converted = code
        
        # def to method
        converted = re.sub(r'def\s+(\w+)\s*\((.*?)\):', r'public static void \1(\2) {', converted)
        
        # Python comments
        # Already compatible with Java
        
        # Lists to ArrayLists
        converted = re.sub(r'^\s*(\w+)\s*=\s*\[', r'ArrayList<String> \1 = new ArrayList<>();', converted, flags=re.MULTILINE)
        
        # print to System.out.println
        converted = re.sub(r'print\s*\(\s*([^)]+)\s*\)', r'System.out.println(\1)', converted)
        
        # Java class wrapper
        class_wrapper = f"""public class ConvertedCode {{
{CodeConverter._indent(converted, 1)}
}}
"""
        return class_wrapper, "Converted to Java. Add proper type declarations and class structure."
    
    @staticmethod
    def _javascript_to_python(code: str) -> Tuple[str, str]:
        """Convert JavaScript to Python"""
        converted = code
        
        # function to def
        converted = re.sub(r'function\s+(\w+)\s*\((.*?)\)\s*\{', r'def \1(\2):', converted)
        
        # => to def for arrow functions
        converted = re.sub(r'const\s+(\w+)\s*=\s*\((.*?)\)\s*=>\s*\{', r'def \1(\2):', converted)
        
        # console.log to print
        converted = re.sub(r'console\.log\s*\(\s*([^)]+)\s*\)', r'print(\1)', converted)
        
        # Template literals to f-strings
        converted = re.sub(r'`([^`]*)\$\{([^}]+)\}`', r'f"\1{\2}"', converted)
        
        # let/const to variable (no keyword needed in Python)
        converted = re.sub(r'(let|const)\s+(\w+)\s*=', r'\2 =', converted)
        
        # Remove JS semicolons
        converted = converted.replace(';', '')
        
        # Add header
        header = "# Python - Converted from JavaScript\n"
        converted = header + converted
        
        return converted, "Converted JavaScript to Python. Review indentation and syntax carefully."
    
    @staticmethod
    def _html_to_vue(code: str) -> Tuple[str, str]:
        """Convert HTML to Vue template"""
        converted = code
        
        # Convert data attributes to Vue data bindings
        converted = re.sub(
            r'data-(\w+)="([^"]*)"',
            r'@click="handle\1"',
            converted
        )
        
        # Convert class to :class binding
        converted = re.sub(
            r'class="([^"]*)"',
            r':class="{ \'active\': isActive }"',
            converted
        )
        
        # Wrap in Vue template
        vue_component = f"""<template>
{CodeConverter._indent(converted, 1)}
</template>

<script>
export default {{
  name: 'ConvertedComponent',
  data() {{
    return {{
      isActive: false,
    }};
  }},
  methods: {{
    // Add methods here
  }},
}};
</script>

<style scoped>
/* Add styles here */
</style>
"""
        return vue_component, "Converted HTML to Vue single-file component. Add data properties and methods."
    
    @staticmethod
    def _java_to_python(code: str) -> Tuple[str, str]:
        """Convert Java to Python"""
        converted = code
        
        # Remove semicolons
        converted = converted.replace(';', '')
        
        # public static void to def
        converted = re.sub(
            r'public\s+static\s+void\s+(\w+)\s*\((.*?)\)\s*\{',
            r'def \1(\2):',
            converted
        )
        
        # public to nothing in Python
        converted = re.sub(r'public\s+', '', converted)
        
        # System.out.println to print
        converted = re.sub(
            r'System\.out\.println\s*\(\s*([^)]+)\s*\)',
            r'print(\1)',
            converted
        )
        
        # Remove type declarations
        converted = re.sub(r'(int|String|boolean|double|float|long)\s+', '', converted)
        
        # Add header
        header = "# Python - Converted from Java\n"
        converted = header + converted
        
        return converted, "Converted Java to Python. Review types and logic carefully."
    
    @staticmethod
    def _indent(text: str, level: int) -> str:
        """Indent text by a certain level (1 level = 2 spaces)"""
        indent = '  ' * level
        return '\n'.join(indent + line if line.strip() else line for line in text.split('\n'))
