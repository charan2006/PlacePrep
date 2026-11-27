export const LANGUAGES = [
  { id: 'python', name: 'Python', monaco: 'python' },
  { id: 'javascript', name: 'JavaScript', monaco: 'javascript' },
  { id: 'java', name: 'Java', monaco: 'java' },
  { id: 'cpp', name: 'C++', monaco: 'cpp' },
] as const

export type LanguageId = (typeof LANGUAGES)[number]['id']

export const PYTHON_RUNNER = `import json
import sys


if __name__ == "__main__":
    data = json.loads(sys.stdin.read())
    print(json.dumps(solve(data)))`

export const DEFAULT_CODE: Record<LanguageId, string> = {
  python: `import json
import sys


def solve(data):
    # Write your solution here. \`data\` is the parsed JSON input.
    return data


if __name__ == "__main__":
    data = json.loads(sys.stdin.read())
    print(json.dumps(solve(data)))`,
  javascript: `function solve(data) {
  // Write your solution here. \`data\` is the parsed JSON input.
  return data;
}

const fs = require('fs');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(solve(data)));`,
  java: `import java.io.*;
import java.util.*;

public class Solution {
    public static void main(String[] args) throws IOException {
        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));
        StringBuilder input = new StringBuilder();
        String line;
        while ((line = br.readLine()) != null) {
            input.append(line).append("\\n");
        }
        // TODO: parse the JSON input and print the JSON result.
        System.out.println(input.toString().trim());
    }
}`,
  cpp: `#include <iostream>
#include <string>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string input, line;
    while (getline(cin, line)) {
        input += line + "\\n";
    }
    // TODO: parse the JSON input and print the JSON result.
    cout << input;
    return 0;
}`,
}

export function starterFor(
  starterCode: Record<string, string> | undefined,
  language: LanguageId
): string {
  // Non-coding questions (mcq/behavioral/system-design) have empty starter_code
  if (!starterCode || Object.keys(starterCode).length === 0) {
    return ''
  }
  return starterCode[language] || DEFAULT_CODE[language]
}

export function monacoLanguage(language: string): string {
  return LANGUAGES.find((entry) => entry.id === language)?.monaco || 'python'
}

export function languageName(language: string): string {
  return LANGUAGES.find((entry) => entry.id === language)?.name || language
}
