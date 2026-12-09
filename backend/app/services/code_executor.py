from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from typing import Any


@dataclass
class ExecutionResult:
    verdict: str
    passed_count: int
    total_count: int
    runtime_ms: int
    memory_kb: int
    error_output: str | None
    case_results: list[dict[str, Any]]


def _isolated_env(work_dir: str) -> dict[str, str]:
    """Minimal environment for subprocess execution — no app secrets."""
    env: dict[str, str] = {
        "PATH": os.environ.get("PATH", ""),
        "TEMP": work_dir,
        "TMP": work_dir,
    }
    if os.name == "nt":
        for key in ("SYSTEMROOT", "COMSPEC", "WINDIR"):
            if key in os.environ:
                env[key] = os.environ[key]
    return env


def _normalize_output(val: Any) -> Any:
    return val


def _values_equal(actual: Any, expected: Any) -> bool:
    if isinstance(expected, bool) != isinstance(actual, bool):
        return False
    return actual == expected


def _build_python_runner(
    user_code: str,
    function_name: str,
    cases: list[dict[str, Any]],
) -> str:
    cases_json = json.dumps(cases)
    return (
        "import json, time, tracemalloc, sys\n"
        f"{user_code}\n\n"
        "def __run_judge():\n"
        f"    cases = json.loads({cases_json!r})\n"
        f"    fn = globals().get({function_name!r})\n"
        "    if fn is None and 'Solution' in globals():\n"
        "        try:\n"
        f"            fn = getattr(globals()['Solution'](), {function_name!r}, None)\n"
        "        except Exception:\n"
        "            fn = None\n"
        "    if fn is None:\n"
        f"        print('__GA_RESULT__' + json.dumps({{'compile_error': 'Function {function_name} not found'}}))\n"
        "        return\n"
        "    results = []\n"
        "    tracemalloc.start()\n"
        "    t0 = time.perf_counter()\n"
        "    for idx, c in enumerate(cases):\n"
        "        try:\n"
        "            args = c['input']\n"
        "            out = fn(*args)\n"
        "            results.append({'index': idx, 'ok': True, 'actual': out})\n"
        "        except Exception as e:\n"
        "            results.append({'index': idx, 'ok': False, 'error': f'{type(e).__name__}: {e}'})\n"
        "    elapsed_ms = int((time.perf_counter() - t0) * 1000)\n"
        "    _, peak = tracemalloc.get_traced_memory()\n"
        "    tracemalloc.stop()\n"
        "    print('__GA_RESULT__' + json.dumps({'runtime_ms': elapsed_ms, 'memory_kb': int(peak // 1024), 'results': results}))\n\n"
        "__run_judge()\n"
    )


def _build_js_runner(
    user_code: str,
    function_name: str,
    cases: list[dict[str, Any]],
) -> str:
    cases_json = json.dumps(cases)
    return (
        f"{user_code}\n\n"
        "(function __runJudge() {\n"
        f"  const cases = {cases_json};\n"
        f"  const fn = typeof {function_name} === 'function' ? {function_name} : null;\n"
        "  if (!fn) {\n"
        f"    console.log('__GA_RESULT__' + JSON.stringify({{ compile_error: 'Function {function_name} not found' }}));\n"
        "    return;\n"
        "  }\n"
        "  const results = [];\n"
        "  const t0 = Date.now();\n"
        "  for (let i = 0; i < cases.length; i++) {\n"
        "    try {\n"
        "      const args = JSON.parse(JSON.stringify(cases[i].input));\n"
        "      const out = fn(...args);\n"
        "      results.push({ index: i, ok: true, actual: out });\n"
        "    } catch (e) {\n"
        "      results.push({ index: i, ok: false, error: String(e && e.message ? e.message : e) });\n"
        "    }\n"
        "  }\n"
        "  const elapsed = Date.now() - t0;\n"
        "  const memKb = Math.round((process.memoryUsage().heapUsed || 0) / 1024);\n"
        "  console.log('__GA_RESULT__' + JSON.stringify({ runtime_ms: elapsed, memory_kb: memKb, results }));\n"
        "})();\n"
    )


def _java_literal(val: Any, typ: str) -> str:
    if typ == "int":
        return str(int(val))
    if typ == "bool":
        return "true" if val else "false"
    if typ == "string":
        escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    if typ == "int[]":
        items = ", ".join(str(int(x)) for x in val)
        return f"new int[]{{{items}}}"
    raise ValueError(f"Unsupported Java type: {typ}")


def _build_java_runner(
    user_code: str,
    function_name: str,
    param_types: list[str],
    return_type: str,
    cases: list[dict[str, Any]],
) -> str:
    case_blocks = []
    for idx, c in enumerate(cases):
        args = ", ".join(_java_literal(v, t) for v, t in zip(c["input"], param_types))
        if return_type == "int[]":
            fmt = (
                "            try {\n"
                f"                int[] res = sol.{function_name}({args});\n"
                '                StringBuilder sb = new StringBuilder("[");\n'
                '                for (int k = 0; k < res.length; k++) { if (k > 0) sb.append(","); sb.append(res[k]); }\n'
                '                sb.append("]");\n'
                f'                out.append("{{\\"index\\":" + {idx} + ",\\"ok\\":true,\\"actual\\":" + sb.toString() + "}}");\n'
                "            } catch (Throwable e) {\n"
                f'                out.append("{{\\"index\\":" + {idx} + ",\\"ok\\":false,\\"error\\":\\"" + e.toString().replace("\\"", "\'") + "\\"}}");\n'
                "            }\n"
            )
        elif return_type == "bool":
            fmt = (
                "            try {\n"
                f"                boolean res = sol.{function_name}({args});\n"
                f'                out.append("{{\\"index\\":" + {idx} + ",\\"ok\\":true,\\"actual\\":" + (res ? "true" : "false") + "}}");\n'
                "            } catch (Throwable e) {\n"
                f'                out.append("{{\\"index\\":" + {idx} + ",\\"ok\\":false,\\"error\\":\\"" + e.toString().replace("\\"", "\'") + "\\"}}");\n'
                "            }\n"
            )
        else:
            fmt = (
                "            try {\n"
                f"                int res = sol.{function_name}({args});\n"
                f'                out.append("{{\\"index\\":" + {idx} + ",\\"ok\\":true,\\"actual\\":" + res + "}}");\n'
                "            } catch (Throwable e) {\n"
                f'                out.append("{{\\"index\\":" + {idx} + ",\\"ok\\":false,\\"error\\":\\"" + e.toString().replace("\\"", "\'") + "\\"}}");\n'
                "            }\n"
            )
        if idx > 0:
            case_blocks.append('            out.append(",");\n' + fmt)
        else:
            case_blocks.append(fmt)

    joined_cases = "".join(case_blocks)
    return (
        "import java.util.*;\n\n"
        f"{user_code}\n\n"
        "public class Main {\n"
        "    public static void main(String[] args) {\n"
        "        Solution sol = new Solution();\n"
        "        long t0 = System.nanoTime();\n"
        "        StringBuilder out = new StringBuilder();\n"
        "        out.append(\"[\");\n"
        f"{joined_cases}"
        "        out.append(\"]\");\n"
        "        long ms = (System.nanoTime() - t0) / 1000000L;\n"
        "        long memKb = (Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory()) / 1024L;\n"
        "        System.out.println(\"__GA_RESULT__{"
        "\\\"runtime_ms\\\":\" + ms + \",\\\"memory_kb\\\":\" + memKb + \",\\\"results\\\":\" + out.toString() + \"}\");\n"
        "    }\n"
        "}\n"
    )


def _cpp_literal(val: Any, typ: str) -> str:
    if typ == "int":
        return str(int(val))
    if typ == "bool":
        return "true" if val else "false"
    if typ == "string":
        escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
        return f'string("{escaped}")'
    if typ == "int[]":
        items = ", ".join(str(int(x)) for x in val)
        return f"vector<int>{{{items}}}"
    raise ValueError(f"Unsupported C++ type: {typ}")


def _build_cpp_runner(
    user_code: str,
    function_name: str,
    param_types: list[str],
    return_type: str,
    cases: list[dict[str, Any]],
) -> str:
    case_blocks = []
    for idx, c in enumerate(cases):
        decls = []
        call_args = []
        for p_idx, (v, t) in enumerate(zip(c["input"], param_types)):
            var_name = f"arg_{idx}_{p_idx}"
            if t == "int[]":
                decls.append(f"        vector<int> {var_name} = {_cpp_literal(v, t)};")
            elif t == "string":
                decls.append(f"        string {var_name} = {_cpp_literal(v, t)};")
            elif t == "bool":
                decls.append(f"        bool {var_name} = {_cpp_literal(v, t)};")
            else:
                decls.append(f"        int {var_name} = {_cpp_literal(v, t)};")
            call_args.append(var_name)
        decl_str = "\n".join(decls)
        args_str = ", ".join(call_args)
        sep = '        cout << ",";\n' if idx > 0 else ""
        if return_type == "int[]":
            print_stmt = (
                f"        auto res_{idx} = sol.{function_name}({args_str});\n"
                f'        cout << "{{\\"index\\":{idx},\\"ok\\":true,\\"actual\\":[";\n'
                f"        for (size_t k = 0; k < res_{idx}.size(); ++k) {{ if (k) cout << \",\"; cout << res_{idx}[k]; }}\n"
                f'        cout << "]}}";\n'
            )
        elif return_type == "bool":
            print_stmt = (
                f"        bool res_{idx} = sol.{function_name}({args_str});\n"
                f'        cout << "{{\\"index\\":{idx},\\"ok\\":true,\\"actual\\":" << (res_{idx} ? "true" : "false") << "}}";\n'
            )
        else:
            print_stmt = (
                f"        int res_{idx} = sol.{function_name}({args_str});\n"
                f'        cout << "{{\\"index\\":{idx},\\"ok\\":true,\\"actual\\":" << res_{idx} << "}}";\n'
            )
        case_blocks.append(f"{sep}    {{\n{decl_str}\n{print_stmt}    }}\n")

    joined = "".join(case_blocks)
    return (
        "#include <iostream>\n#include <vector>\n#include <string>\n#include <chrono>\n"
        "using namespace std;\n\n"
        f"{user_code}\n\n"
        "int main() {\n"
        "    Solution sol;\n"
        "    auto t0 = chrono::steady_clock::now();\n"
        '    cout << "__GA_RESULT__";\n'
        '    cout << "{\\"results\\":[";\n'
        f"{joined}"
        '    cout << "]";\n'
        "    auto ms = chrono::duration_cast<chrono::milliseconds>(chrono::steady_clock::now() - t0).count();\n"
        '    cout << ",\\"runtime_ms\\":" << ms << ",\\"memory_kb\\":0}\\n";\n'
        "    return 0;\n"
        "}\n"
    )


def execute_submission(
    *,
    language: str,
    code: str,
    function_name: str,
    param_types: list[str],
    return_type: str,
    test_cases: list[dict[str, Any]],
    time_limit_ms: int = 2500,
    memory_limit_mb: int = 128,
    hide_hidden_details: bool = True,
) -> ExecutionResult:
    """
    Execute untrusted user code in an isolated temporary directory subprocess.
    Never runs user code inside the FastAPI process.
    """
    if not test_cases:
        return ExecutionResult(
            verdict="Runtime Error",
            passed_count=0,
            total_count=0,
            runtime_ms=0,
            memory_kb=0,
            error_output="No test cases provided.",
            case_results=[],
        )

    timeout_s = max(1.0, time_limit_ms / 1000.0)

    with tempfile.TemporaryDirectory(prefix="ga_judge_") as work_dir:
        env = _isolated_env(work_dir)
        cmd: list[str]

        if language == "python":
            src = os.path.join(work_dir, "solution.py")
            with open(src, "w", encoding="utf-8") as f:
                f.write(_build_python_runner(code, function_name, test_cases))
            cmd = [sys.executable, "-I", src]

        elif language == "javascript":
            node_bin = shutil.which("node")
            if not node_bin:
                return ExecutionResult("Compilation Error", 0, len(test_cases), 0, 0, "Node.js runtime not found.", [])
            src = os.path.join(work_dir, "solution.js")
            with open(src, "w", encoding="utf-8") as f:
                f.write(_build_js_runner(code, function_name, test_cases))
            cmd = [node_bin, f"--max-old-space-size={memory_limit_mb}", src]

        elif language == "java":
            javac_bin = shutil.which("javac")
            java_bin = shutil.which("java")
            if not javac_bin or not java_bin:
                return ExecutionResult("Compilation Error", 0, len(test_cases), 0, 0, "Java JDK not found on server.", [])
            src = os.path.join(work_dir, "Main.java")
            with open(src, "w", encoding="utf-8") as f:
                f.write(_build_java_runner(code, function_name, param_types, return_type, test_cases))
            comp = subprocess.run(
                [javac_bin, src],
                cwd=work_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=10.0,
            )
            if comp.returncode != 0:
                return ExecutionResult(
                    "Compilation Error",
                    0,
                    len(test_cases),
                    0,
                    0,
                    (comp.stderr or comp.stdout or "Java compilation failed.")[:2000],
                    [],
                )
            cmd = [java_bin, f"-Xmx{memory_limit_mb}m", "-cp", work_dir, "Main"]

        elif language == "cpp":
            gpp_bin = shutil.which("g++") or shutil.which("clang++")
            if not gpp_bin:
                return ExecutionResult(
                    "Compilation Error",
                    0,
                    len(test_cases),
                    0,
                    0,
                    "C++ compiler (g++/clang++) is not installed on this host.",
                    [],
                )
            src = os.path.join(work_dir, "solution.cpp")
            exe = os.path.join(work_dir, "solution.exe" if os.name == "nt" else "solution")
            with open(src, "w", encoding="utf-8") as f:
                f.write(_build_cpp_runner(code, function_name, param_types, return_type, test_cases))
            comp = subprocess.run(
                [gpp_bin, "-std=c++17", "-O2", src, "-o", exe],
                cwd=work_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=12.0,
            )
            if comp.returncode != 0:
                return ExecutionResult(
                    "Compilation Error",
                    0,
                    len(test_cases),
                    0,
                    0,
                    (comp.stderr or comp.stdout or "C++ compilation failed.")[:2000],
                    [],
                )
            cmd = [exe]
        else:
            return ExecutionResult("Compilation Error", 0, len(test_cases), 0, 0, f"Unsupported language: {language}", [])

        t_start = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                cwd=work_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                verdict="Time Limit Exceeded",
                passed_count=0,
                total_count=len(test_cases),
                runtime_ms=int((time.perf_counter() - t_start) * 1000),
                memory_kb=0,
                error_output=f"Execution exceeded {time_limit_ms} ms time limit.",
                case_results=[],
            )

        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or f"Process exited with code {proc.returncode}")[:2000]
            verdict = "Memory Limit Exceeded" if ("MemoryError" in err or "OutOfMemoryError" in err) else "Runtime Error"
            return ExecutionResult(
                verdict=verdict,
                passed_count=0,
                total_count=len(test_cases),
                runtime_ms=int((time.perf_counter() - t_start) * 1000),
                memory_kb=0,
                error_output=err,
                case_results=[],
            )

        marker = "__GA_RESULT__"
        stdout = proc.stdout or ""
        idx = stdout.rfind(marker)
        if idx == -1:
            return ExecutionResult(
                verdict="Runtime Error",
                passed_count=0,
                total_count=len(test_cases),
                runtime_ms=int((time.perf_counter() - t_start) * 1000),
                memory_kb=0,
                error_output=(proc.stderr or stdout or "No judge output produced.")[:2000],
                case_results=[],
            )

        try:
            payload = json.loads(stdout[idx + len(marker):].strip().splitlines()[0])
        except Exception as exc:
            return ExecutionResult(
                verdict="Runtime Error",
                passed_count=0,
                total_count=len(test_cases),
                runtime_ms=0,
                memory_kb=0,
                error_output=f"Failed to parse judge output: {exc}",
                case_results=[],
            )

        if payload.get("compile_error"):
            return ExecutionResult(
                verdict="Compilation Error",
                passed_count=0,
                total_count=len(test_cases),
                runtime_ms=0,
                memory_kb=0,
                error_output=str(payload["compile_error"]),
                case_results=[],
            )

        runtime_ms = int(payload.get("runtime_ms", 0))
        memory_kb = int(payload.get("memory_kb", 0))
        if memory_kb > memory_limit_mb * 1024:
            return ExecutionResult(
                verdict="Memory Limit Exceeded",
                passed_count=0,
                total_count=len(test_cases),
                runtime_ms=runtime_ms,
                memory_kb=memory_kb,
                error_output=f"Memory usage ({memory_kb} KB) exceeded {memory_limit_mb} MB limit.",
                case_results=[],
            )

        raw_results = payload.get("results", [])
        passed = 0
        case_results: list[dict[str, Any]] = []
        first_error: str | None = None

        for i, tc in enumerate(test_cases):
            r = raw_results[i] if i < len(raw_results) else {"ok": False, "error": "Missing result"}
            is_hidden = bool(tc.get("hidden", False))
            if not r.get("ok"):
                if first_error is None:
                    first_error = str(r.get("error", "Runtime error"))
                case_results.append(
                    {
                        "index": i,
                        "hidden": is_hidden,
                        "passed": False,
                        "error": str(r.get("error", "Runtime error")) if (not is_hidden or not hide_hidden_details) else "Hidden test case error",
                    }
                )
                continue

            actual = r.get("actual")
            expected = tc.get("expected")
            ok = _values_equal(actual, expected)
            if ok:
                passed += 1

            entry: dict[str, Any] = {
                "index": i,
                "hidden": is_hidden,
                "passed": ok,
            }
            if not is_hidden or not hide_hidden_details:
                entry["input"] = tc.get("input")
                entry["expected"] = expected
                entry["actual"] = actual
            case_results.append(entry)

        if first_error and passed < len(test_cases):
            verdict = "Runtime Error"
        elif passed == len(test_cases):
            verdict = "Accepted"
        else:
            verdict = "Wrong Answer"

        return ExecutionResult(
            verdict=verdict,
            passed_count=passed,
            total_count=len(test_cases),
            runtime_ms=runtime_ms,
            memory_kb=memory_kb,
            error_output=first_error,
            case_results=case_results,
        )
