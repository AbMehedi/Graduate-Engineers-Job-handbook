---
description: How source text becomes execution, how type systems differ, and how closures and argument passing really work.
---

# 12. Programming Language Theory

Once you know how a language turns text into execution, you can learn a new one in days. You can also explain most of the "weird" behaviour in Python, JavaScript and Java.
{ .lead }

Useful for **backend** engineers and for every coding interview
{ .meta }

## 12.1 Syntax and semantics

- **Syntax** says which texts are valid programs.
- **Semantics** says what a valid program means when it runs.

`x = x + 1` is valid syntax in Python, C and JavaScript, but the meaning differs once `x` is large. Python integers grow without limit. JavaScript numbers are 64-bit floats, so they lose whole-number precision above $2^{53}$. Overflow of a signed `int` in C is *undefined behaviour*, which means the compiler may assume it never happens.

```python
print(2 ** 53 + 1)               # Python integers are exact
print(int(float(2 ** 53) + 1))   # a 64-bit float cannot hold this number
```

```text title="Output"
9007199254740993
9007199254740992
```

### Grammars

Syntax is defined by a grammar. This one covers arithmetic:

```text
expr   → term   (("+" | "-") term)*
term   → factor (("*" | "/") factor)*
factor → NUMBER | NAME | "(" expr ")"
```

Precedence is built into the shape. A `term` is complete before `expr` sees it, so `2 + 3 * 4` can only be read as `2 + (3 * 4)`. Brackets nest to any depth, which a true regular expression cannot match. That is why you should not parse HTML or code with one.

## 12.2 The compilation pipeline

<figure markdown="span">
![Six stages. The lexer turns source text into tokens, the parser builds a syntax tree, names and types are checked to give intermediate code, the optimiser improves it, and the code generator writes machine code or bytecode](../assets/figures/ch12-stages.svg)
<figcaption>Each stage works on the result of the one before it. Most errors you see come from the first four.</figcaption>
</figure>

Take `x = 2 * y`:

| Stage | Result |
|---|---|
| Lexer | `NAME x`, `=`, `NUMBER 2`, `*`, `NAME y` |
| Parser | `Assign(x, BinOp(2, Mult, y))` |
| Semantic analysis | Is `y` defined? Can it be multiplied? |
| Optimiser | Fold constants, inline small functions, remove dead code |
| Code generator | Machine code (C, Rust, Go) or bytecode (Java, Python, C#) |

Python lets you look at each stage:

```python
import ast

tree = ast.parse("x = 2 * y")
print(ast.dump(tree.body[0]))

seconds_per_day = compile("24 * 60 * 60", "<demo>", "eval")
print(86400 in seconds_per_day.co_consts)      # folded at compile time
```

```text title="Output"
Assign(targets=[Name(id='x', ctx=Store())], value=BinOp(left=Constant(value=2), op=Mult(), right=Name(id='y', ctx=Load())))
True
```

## 12.3 Compiled, interpreted and in between

| Model | How it runs | Examples | Trade-off |
|---|---|---|---|
| Ahead of time | Source → machine code, before running | C, C++, Rust, Go | Fast start and execution. Needs a build for each platform |
| Bytecode interpreter | Source → bytecode → a loop executes it | CPython | Portable and dynamic, but slower |
| Bytecode plus JIT | Hot code is compiled to machine code while running | Java (HotSpot), C#, JavaScript (V8), PyPy | Fast after warm-up. Uses more memory |
| Transpiled | Source → another high-level language | TypeScript → JavaScript | Adds types and features. Debug through source maps |

"Compiled" and "interpreted" describe an **implementation**, not a language. Python has CPython (a bytecode interpreter with an experimental JIT since 3.13) and PyPy (a mature JIT).

**Why can a JIT beat an interpreter so clearly?** It watches real values. If `a + b` has only ever seen integers, it emits one add instruction plus a cheap check. If a string turns up later, the check fails and execution falls back to the slow path.

## 12.4 Type systems

| Question | One answer | The other |
|---|---|---|
| When are types checked? | **Static**: before running (Java, Go, Rust, TypeScript) | **Dynamic**: while running (Python, JavaScript, Ruby) |
| Are conversions silent? | **Strong**: `"1" + 1` is an error (Python) | **Weak**: `"1" + 1` gives `"11"` (JavaScript) |
| Are types written down? | Explicit annotations | Inferred (Rust, Kotlin, TypeScript locals) |
| What makes types match? | **Nominal**: the declared name (Java) | **Structural**: the shape (TypeScript, Go interfaces, Python `Protocol`) |

The first two rows are independent. Python is dynamic *and* strong. C is static and fairly weak.

```python
from typing import Protocol

class Notifier(Protocol):                        # a shape, not a parent class
    def send(self, to: str, msg: str) -> None: ...

class EmailNotifier:                             # never mentions Notifier
    def send(self, to: str, msg: str) -> None:
        print(f"email {to}: {msg}")

def alert(n: Notifier) -> None:
    n.send("oncall@example.com", "disk 95% full")

alert(EmailNotifier())                           # type checkers accept this
```

```text title="Output"
email oncall@example.com: disk 95% full
```

Python ignores annotations at run time. Tools such as mypy or pyright check them, so run one in CI. **Generics** (`list[int]`, `dict[str, User]`) let one piece of code work for many types without losing checks.

!!! tip "What a type checker proves"

    A type checker proves that whole *classes* of error cannot happen, for every input. A test proves that one input works. You want both: types for "this is never `None` here", tests for "the discount is right".

## 12.5 Scope and closures

Python looks a name up in four places, in order: **L**ocal, **E**nclosing function, **G**lobal, **B**uilt-in. A **closure** is a function together with the variables it captured.

```python
def make_counter():
    count = 0                    # survives after make_counter returns
    def inc():
        nonlocal count           # use the enclosing variable, not a new local
        count += 1
        return count
    return inc

a, b = make_counter(), make_counter()
print(a(), a(), a(), b())        # each closure has its own count
```

```text title="Output"
1 2 3 1
```

Closures capture the **variable**, not its value at that moment. This is a favourite interview trap:

```python
late = [lambda: i for i in range(3)]
print([f() for f in late])       # all read i after the loop has ended

bound = [lambda i=i: i for i in range(3)]
print([f() for f in bound])      # a default is evaluated straight away
```

```text title="Output"
[2, 2, 2]
[0, 1, 2]
```

## 12.6 Evaluation and argument passing

| Concept | Meaning | Examples |
|---|---|---|
| Eager evaluation | Arguments are computed before the call | Most languages |
| Lazy evaluation | Computed only when needed | Haskell, Python generators, `and` / `or` |
| Pass by value | The function gets a copy | C integers, Go structs |
| Pass by reference | The function can rebind the caller's variable | C++ `&`, C# `ref` |
| Pass by sharing | The function gets a reference to the same object | Python, JavaScript and Java objects |

With sharing, **changing the object is visible to the caller and rebinding the name is not**:

```python
def mutate(xs): xs.append(4)     # changes the shared object
def rebind(xs): xs = [9]         # only moves the local name

nums = [1, 2, 3]
mutate(nums); rebind(nums)
print(nums)

def add(item, bucket=[]):        # the default list is created ONCE
    bucket.append(item)
    return bucket

add("Ayesha's order")
print(add("Rafi's order"))       # Rafi sees Ayesha's data
```

```text title="Output"
[1, 2, 3, 4]
["Ayesha's order", "Rafi's order"]
```

In a web server, that last bug leaks one customer's data to the next. Use `bucket=None` and create the list inside the function.

## 12.7 Runtimes and memory

A runtime provides what the code needs while running: memory management, exceptions, threads and method lookup.

| Language | Runtime | Memory model |
|---|---|---|
| C | Minimal | Manual `malloc` and `free` |
| Rust | Minimal | Ownership checked at compile time, no garbage collector |
| Go | Goroutine scheduler and GC | Escape analysis, concurrent GC |
| Java, Kotlin | JVM with JIT | Generational collectors (G1, ZGC) |
| Python | CPython VM | Reference counting and a cycle collector |
| JavaScript | V8, SpiderMonkey | One event loop per thread, GC |

## 12.8 Paradigms

**Imperative** code says how, step by step. **Declarative** code says what (SQL, HTML, Terraform). **Object-oriented** and **functional** styles are the subject of [Chapter 13](13-oop-and-fp.md). **Logic** languages (Prolog, Datalog) search for facts that satisfy rules, and the **actor** model (Erlang, Akka) builds concurrency from isolated processes that exchange messages. Most modern languages support several.

## 12.9 Real problem: letting customers write formulas

**Situation.** An e-commerce platform wants merchants to type their own shipping rules, such as `50 + 12 * weight`. A developer ships it in one line: `eval(rule)`. A security reviewer blocks the release. Why, and what should replace it?

**Model.** `eval` runs the full Python language. A merchant can write `__import__("os").system("...")` and run commands on your server. Hiding the built-in functions does not fix this, because Python objects lead back to almost everything. The merchant needs a *much smaller language* than Python, so define one: numbers, a few names, four operators and brackets.

**Analysis.** Two designs are possible:

| Approach | How it works | Weakness |
|---|---|---|
| Blocklist | Reject text containing `import`, `__`, `open`… | You must think of every attack. Attackers need only one you missed |
| **Allowlist on the syntax tree** | Parse, then accept only known node types | Anything new is rejected by default |

The parser from section 12.2 does the hard part. We then walk the tree and evaluate only what we recognise:

```python
import operator

OPS = {ast.Add: operator.add, ast.Sub: operator.sub,
       ast.Mult: operator.mul, ast.Div: operator.truediv}

def evaluate(rule: str, **names: float) -> float:
    if len(rule) > 200:
        raise ValueError("rule too long")
    def walk(node):
        match node:
            case ast.Expression(body=body):
                return walk(body)
            case ast.Constant(value=int() | float() as v) if v is not True and v is not False:
                return v
            case ast.Name(id=name) if name in names:
                return names[name]
            case ast.BinOp(left=l, op=op, right=r) if type(op) in OPS:
                return OPS[type(op)](walk(l), walk(r))
        raise ValueError(f"not allowed: {type(node).__name__}")
    return walk(ast.parse(rule, mode="eval"))

print(evaluate("50 + 12 * weight", weight=3))
for bad in ('__import__("os").system("id")', "weight.__class__", "9 ** 9 ** 9"):
    try:
        evaluate(bad, weight=3)
    except ValueError as e:
        print(f"{bad:32s} {e}")
```

```text title="Output"
86
__import__("os").system("id")    not allowed: Call
weight.__class__                 not allowed: Attribute
9 ** 9 ** 9                      not allowed: BinOp
```

The last rule is not an attack on data. `9 ** 9 ** 9` has about 370 million digits and would freeze the server. Leaving out `**` removes the problem.

**Decision.** Ship the allowlist evaluator. Check each rule when the merchant *saves* it, so that errors appear in the editor and not at checkout. Store the rule text and re-check it on load.

**Where the model breaks.** Division by zero and unknown names still raise errors at run time, so decide what the customer sees. If merchants later need conditions and loops, do not keep growing this. Use an embedded language designed for untrusted code, such as CEL or a WebAssembly sandbox with time and memory limits.

## Pitfalls

- **Mutable default arguments** in Python.
- **Late-binding closures** created in loops.
- **Treating floats as exact.** `0.1 + 0.2 != 0.3`. See [Chapter 31](../part-5/31-numerical-methods.md).
- **Believing Python has no compile step.** It compiles to bytecode, cached in `__pycache__`.
- **Running `eval` on input you did not write.**

## Interview questions

??? question "What is the difference between compilation and interpretation?"

    Compilation translates a program into another form before it runs. Interpretation executes it through a runtime. Most modern languages do both: compile to bytecode, interpret it, then JIT-compile the hot parts.

??? question "Explain static and dynamic typing, and strong and weak typing."

    Static or dynamic is about *when* types are checked. Strong or weak is about how freely values are converted. They are separate: Python is dynamic and strong.

??? question "What is a closure?"

    A function bundled with the variables it uses from its enclosing scope. It keeps those variables alive after the outer function returns.

??? question "Does Python pass by value or by reference?"

    Neither exactly. It passes a reference to the object. Mutating the object is visible to the caller. Rebinding the parameter is not.

??? question "What does a JIT do that an interpreter does not?"

    It compiles frequently executed code to machine code at run time, using the types it has observed, and falls back if they change.

??? question "Why should you not parse nested structures with a regular expression?"

    Regular expressions describe regular languages, which cannot count nesting depth. Nested brackets need a grammar and a parser with a stack.

!!! abstract "On the job"

    You will use this to read stack traces, find default-argument and closure bugs, introduce a type checker, and choose a language for a new service.
