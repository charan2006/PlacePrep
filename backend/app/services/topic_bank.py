"""Built-in placement question bank for topics the seed bank often lacks.

Used when the question bank has no (or too few) questions for a plan topic so
modules never receive off-topic coding problems as filler.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

# Canonical topic aliases → bank topic key
TOPIC_ALIASES = {
    "linux basics": "linux",
    "linux-basics": "linux",
    "linux fundamentals": "linux",
    "bash": "bash",
    "bash scripting": "bash",
    "shell": "bash",
    "shell scripting": "bash",
    "unix": "linux",
    "machine learning": "machine-learning",
    "ml": "machine-learning",
    "operating systems": "operating-systems",
    "os": "operating-systems",
    "computer networks": "networking",
    "network": "networking",
    "networks": "networking",
    "tcp/ip": "networking",
    "databases": "databases",
    "database": "databases",
    "dbms": "databases",
    "sql basics": "sql",
    "system design": "system-design",
    "sys design": "system-design",
    "oop": "oop",
    "object oriented": "oop",
    "object-oriented": "oop",
    "object-oriented programming": "oop",
    "cs fundamentals": "cs-fundamentals",
    "computer science": "cs-fundamentals",
    "devops": "devops",
    "ci/cd": "devops",
    "cicd": "devops",
    "git": "git",
    "version control": "git",
    "mock interview": "behavioral",
    "mock-interview": "behavioral",
    "hr round": "behavioral",
    "communication": "behavioral",
    "ml basics": "machine-learning",
    "ml-basics": "machine-learning",
    "basic ml": "machine-learning",
    "data structures": "arrays",
    "dsa": "arrays",
    "algorithms": "arrays",
    "js": "javascript",
    "node": "node.js",
    "nodejs": "node.js",
    "node js": "node.js",
    "react.js": "react",
    "reactjs": "react",
    "react js": "react",
    "mongo": "mongodb",
    "mongo db": "mongodb",
    "cpp": "c++",
    "c plus plus": "c++",
    "rest api": "rest",
    "rest apis": "rest",
    "api design": "api-design",
    "api-design": "api-design",
    "linked list": "linked-lists",
    "linked list": "linked-lists",
    "hash map": "hash-tables",
    "hashmap": "hash-tables",
    "hash map": "hash-tables",
    "hashtable": "hash-tables",
    "hash tables": "hash-tables",
    "binary trees": "trees",
    "tree": "trees",
    "graph": "graphs",
    "string": "strings",
    "array": "arrays",
    "dynamic programming": "dynamic-programming",
    "dp": "dynamic-programming",
    "concurrency": "concurrency",
    "concurrent": "concurrency",
    "multithreading": "concurrency",
    "statistics": "statistics",
    "stats": "statistics",
    "python": "python",
}


def normalize_topic(topic: str) -> str:
    t = (topic or "").strip().lower().replace("_", "-")
    if not t:
        return ""
    if t in TOPIC_ALIASES:
        return TOPIC_ALIASES[t]
    # collapse spaces to hyphens for matching
    spaced = t.replace("-", " ")
    if spaced in TOPIC_ALIASES:
        return TOPIC_ALIASES[spaced]
    return t


def topic_aliases_for(topic: str) -> List[str]:
    """Canonical key plus common aliases used in plans/roles."""
    key = normalize_topic(topic)
    aliases = {key, (topic or "").strip().lower()}
    reverse = {v: k for k, v in TOPIC_ALIASES.items()}
    for alias, canon in TOPIC_ALIASES.items():
        if canon == key:
            aliases.add(alias)
    # reverse map extras
    for alias, canon in list(TOPIC_ALIASES.items()):
        if canon == key:
            aliases.add(alias)
    _ = reverse
    return sorted(a for a in aliases if a)


def _mcq(
    title: str,
    topic: str,
    difficulty: str,
    description: str,
    options: List[str],
    answer_index: int,
    explanation: str,
    tags: List[str],
) -> Dict[str, Any]:
    letters = ["A", "B", "C", "D", "E"]
    answer = letters[answer_index]
    return {
        "title": title,
        "topic": topic,
        "difficulty": difficulty,
        "type": "mcq",
        "description": description,
        "constraints": None,
        "examples": [
            {
                "options": options,
                "answer": answer,
                "explanation": explanation,
            }
        ],
        "starter_code": {},
        "solution": f"{answer}. {options[answer_index]}",
        "explanation": explanation,
        "time_limit_minutes": 10,
        "tags": tags,
        "source": "seeded",
        "verified": True,
    }


def _open(
    title: str,
    topic: str,
    difficulty: str,
    qtype: str,
    description: str,
    model_answer: str,
    explanation: str,
    tags: List[str],
) -> Dict[str, Any]:
    return {
        "title": title,
        "topic": topic,
        "difficulty": difficulty,
        "type": qtype,
        "description": description,
        "constraints": "Write or speak a structured answer. Compare with the model answer.",
        "examples": [],
        "starter_code": {},
        "solution": model_answer,
        "explanation": explanation,
        "time_limit_minutes": 20 if qtype != "behavioral" else 15,
        "tags": tags,
        "source": "seeded",
        "verified": True,
    }


# Placement-focused catalog keyed by canonical topic
TOPIC_BANK: Dict[str, List[Dict[str, Any]]] = {
    "linux": [
        _mcq(
            "Linux Filesystem Hierarchy",
            "linux",
            "easy",
            "Which directory hierarchy standard is used by Linux? Select the best answer.",
            ["/etc stores system configuration files", "/home stores user home directories only under /root", "/bin is for kernel modules only", "/var stores temporary files exclusively"],
            0,
            "FHS (Filesystem Hierarchy Standard): /etc = config, /home = user homes, /var = variable data, /bin = essential binaries.",
            ["linux", "filesystem", "fhs"],
        ),
        _mcq(
            "Linux Permissions",
            "linux",
            "medium",
            "A file has mode 754. What does the owner permission mean?",
            ["rwx — read, write, execute", "r-- — read only", "rw- — read and write", "--- — no permissions"],
            0,
            "7 = rwx for owner. 5 = r-x for group, 4 = r-- for others.",
            ["linux", "permissions", "chmod"],
        ),
        _mcq(
            "Process vs Thread",
            "linux",
            "medium",
            "Which statement about Linux processes and threads is correct?",
            [
                "Threads share the same address space; processes do not",
                "Processes always share memory with threads",
                "Threads cannot be scheduled independently",
                "Processes cannot communicate at all",
            ],
            0,
            "Threads share process address space; processes have separate address spaces and communicate via IPC.",
            ["linux", "processes", "threads"],
        ),
        _open(
            "Explain Linux Boot Process",
            "linux",
            "medium",
            "system-design",
            "Walk through the Linux boot process from power-on to login prompt. Mention BIOS/UEFI, bootloader, kernel, init/systemd.",
            "1) Firmware (BIOS/UEFI) POST and device init. 2) Bootloader (GRUB) loads kernel + initramfs. 3) Kernel initializes hardware and mounts rootfs. 4) Init system (systemd) starts services and reaches target (multi-user/graphical).",
            "Interviewers expect a clear ordered narrative with component names.",
            ["linux", "boot", "systemd"],
        ),
        _open(
            "Linux Interview: Signals and Traps",
            "linux",
            "hard",
            "mcq",
            "Describe SIGKILL vs SIGTERM. When would you use each when stopping a stuck service?",
            "SIGTERM (15) asks the process to terminate gracefully (cleanup). SIGKILL (9) cannot be caught/ignored and forces kill. Prefer SIGTERM first; use SIGKILL only if the process ignores SIGTERM.",
            "Graceful shutdown first; force kill is last resort.",
            ["linux", "signals", "ops"],
        ),
        _mcq(
            "Linux Disk and Inodes",
            "linux",
            "medium",
            "A Linux filesystem is full but `df -h` shows free space. What is a likely cause?",
            [
                "Too many small files exhausting inodes",
                "CPU throttling",
                "Missing DNS resolver",
                "Wrong timezone",
            ],
            0,
            "Inodes can be exhausted while blocks remain free. Check with `df -i`.",
            ["linux", "disk", "inodes"],
        ),
        _open(
            "Linux Networking Commands",
            "linux",
            "easy",
            "mcq",
            "Which commands would you use to troubleshoot connectivity: check IP, open ports, and reachability?",
            "ip addr / ifconfig (IP), ss -tulpn or netstat (listen ports), ping (reachability), traceroute/path (path), dig/nslookup (DNS).",
            "Structured troubleshooting wins interviews.",
            ["linux", "networking", "troubleshooting"],
        ),
        _mcq(
            "Linux Users and Groups",
            "linux",
            "easy",
            "Which file stores user account information in Linux?",
            ["/etc/passwd", "/etc/hosts", "/etc/resolv.conf", "/etc/issue"],
            0,
            "/etc/passwd has user entries; passwords live in /etc/shadow.",
            ["linux", "users", "security"],
        ),
    ],
    "bash": [
        _mcq(
            "Bash Scripting Basics",
            "bash",
            "easy",
            "In a bash script, how do you read a command-line argument?",
            ["$1, $2, ...", "$@", "only via env vars", "arguments are not supported"],
            0,
            "$1 is first arg; $@ is all args; $0 is script name.",
            ["bash", "scripting"],
        ),
        _open(
            "Write a Bash One-Liner",
            "bash",
            "medium",
            "mcq",
            "How would you list the 10 largest files under /var/log recursively?",
            "find /var/log -type f -printf '%s %p\\n' | sort -nr | head -10  (or du -ah /var/log | sort -hr | head)",
            "Find + sort by size + head is the expected pattern.",
            ["bash", "find", "logs"],
        ),
        _mcq(
            "Bash Pipes and Redirection",
            "bash",
            "easy",
            "What does `cmd1 | cmd2` do in bash?",
            [
                "Pipes stdout of cmd1 into stdin of cmd2",
                "Runs cmd1 and cmd2 in parallel",
                "Copies cmd1 to cmd2",
                "Redirects cmd2 into a file",
            ],
            0,
            "Pipe connects stdout → stdin.",
            ["bash", "pipes"],
        ),
        _mcq(
            "Bash Exit Codes",
            "bash",
            "medium",
            "After a successful command, what is `$?`?",
            ["0", "1", "255", "empty always"],
            0,
            "0 means success; non-zero is failure.",
            ["bash", "exit-codes"],
        ),
    ],
    "networking": [
        _mcq(
            "OSI Model Layers",
            "networking",
            "easy",
            "Which OSI layer is responsible for end-to-end reliability and flow control?",
            ["Transport (Layer 4)", "Network (Layer 3)", "Data Link (Layer 2)", "Application (Layer 7)"],
            0,
            "TCP/UDP live at transport; routing at network; Ethernet at data link.",
            ["networking", "osi"],
        ),
        _mcq(
            "TCP vs UDP",
            "networking",
            "medium",
            "When is UDP preferred over TCP?",
            [
                "Low-latency loss-tolerant traffic (DNS, video, gaming)",
                "When you need guaranteed ordered delivery always",
                "For filesystem mounts only",
                "When encryption is required only",
            ],
            0,
            "UDP trades reliability for lower latency; TCP guarantees order/reliability.",
            ["networking", "tcp", "udp"],
        ),
        _mcq(
            "HTTP Status Codes",
            "networking",
            "easy",
            "Which status code means the client sent a bad request (syntax/validation)?",
            ["400", "401", "403", "500"],
            0,
            "400 Bad Request; 401 auth; 403 forbidden; 500 server error.",
            ["http", "networking"],
        ),
        _open(
            "Debug High Latency",
            "networking",
            "hard",
            "system-design",
            "Users report high latency to your API. Walk through a network troubleshooting plan.",
            "1) Check client→edge RTT (ping/traceroute). 2) Check DNS resolution time. 3) Check TLS handshake. 4) Check server app metrics and DB queries. 5) Check packet loss/jitter and ISP path. 6) Compare regions/CDN. Isolate network vs app layer.",
            "Layered isolation is key.",
            ["networking", "latency", "debugging"],
        ),
        _mcq(
            "DNS Resolution",
            "networking",
            "medium",
            "What does DNS primarily do?",
            [
                "Translate domain names to IP addresses",
                "Encrypt HTTP traffic",
                "Allocate CPU cores",
                "Compile source code",
            ],
            0,
            "DNS maps names to IPs (and other records).",
            ["networking", "dns"],
        ),
    ],
    "databases": [
        _mcq(
            "Indexing",
            "databases",
            "medium",
            "What is a primary trade-off of adding a B-tree index?",
            [
                "Faster reads, slower writes and more storage",
                "Slower reads, faster writes",
                "No trade-off",
                "Disables transactions",
            ],
            0,
            "Indexes speed lookups but cost insert/update maintenance and space.",
            ["databases", "indexes"],
        ),
        _open(
            "Normalization Overview",
            "databases",
            "medium",
            "system-design",
            "Explain 1NF, 2NF, and 3NF with a short example.",
            "1NF: atomic columns, no repeating groups. 2NF: 1NF + no partial dependency on part of a composite key. 3NF: 2NF + no transitive dependency (non-key attributes depend only on the key).",
            "Example: student_id → dept_name → dept_head violates 3NF if dept_head depends on dept_name not student_id.",
            ["databases", "normalization"],
        ),
        _mcq(
            "Transactions ACID",
            "databases",
            "medium",
            "Which property ensures a transaction either fully completes or has no effect?",
            ["Atomicity", "Isolation", "Durability", "Consistency"],
            0,
            "Atomicity = all-or-nothing.",
            ["databases", "acid"],
        ),
    ],
    "sql": [
        _mcq(
            "SQL Joins",
            "sql",
            "easy",
            "Which JOIN returns only rows with matching keys in both tables?",
            ["INNER JOIN", "LEFT JOIN", "FULL OUTER JOIN", "CROSS JOIN"],
            0,
            "INNER requires matches on both sides.",
            ["sql", "joins"],
        ),
        _open(
            "Write a Group-By Query",
            "sql",
            "medium",
            "sql",
            "Table orders(id, customer_id, amount, created_at). Write SQL for total spend per customer for 2024, only customers with spend > 1000.",
            "SELECT customer_id, SUM(amount) AS total_spend FROM orders WHERE created_at >= '2024-01-01' AND created_at < '2025-01-01' GROUP BY customer_id HAVING SUM(amount) > 1000 ORDER BY total_spend DESC;",
            "WHERE filters rows; HAVING filters groups after aggregation.",
            ["sql", "aggregation"],
        ),
        _mcq(
            "WHERE vs HAVING",
            "sql",
            "easy",
            "WHERE and HAVING differ mainly because:",
            [
                "WHERE filters rows before aggregation; HAVING filters groups after",
                "HAVING is always faster",
                "WHERE only works on views",
                "They are interchangeable",
            ],
            0,
            "Classic aggregation filter distinction.",
            ["sql", "aggregation"],
        ),
        _open(
            "Find Second Highest Salary",
            "sql",
            "medium",
            "sql",
            "Write SQL to find the second highest distinct salary from table employees(salary).",
            "SELECT DISTINCT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 1;  -- or DENSE_RANK() over (ORDER BY salary DESC) = 2",
            "DISTINCT avoids ties on same rank counting twice incorrectly depending on requirement.",
            ["sql", "interview"],
        ),
    ],
    "system-design": [
        _open(
            "Design a URL Shortener",
            "system-design",
            "medium",
            "system-design",
            "Design a URL shortening service like bit.ly. Cover APIs, storage, scaling, and collisions.",
            "API: POST /shorten {url} → code; GET /{code} → 301. Storage: key(code)→url; generate unique codes (base62 counter or hash). Scale: cache hot redirects, DB replication, CDN for reads. Collisions: check unique index / retry. Analytics optional via async events.",
            "Clarify requirements first (read/write ratio, TTL, custom aliases).",
            ["system-design", "shortener"],
        ),
        _open(
            "Design a Chat System",
            "system-design",
            "hard",
            "system-design",
            "Design WhatsApp-like messaging. Focus on delivery, ordering, and presence.",
            "Clients → gateway → message service; store messages; fan-out to recipients. Use sequences for ordering per conversation, ACKs for delivery, WebSocket/SSE for real-time. Presence via heartbeat. Offline queue + push. Shard by user_id/conversation_id.",
            "Trade-offs: push vs pull, consistency vs availability.",
            ["system-design", "messaging"],
        ),
        _open(
            "Rate Limiter Design",
            "system-design",
            "medium",
            "system-design",
            "Design a distributed rate limiter for a public API.",
            "Token bucket or sliding window. Central store: Redis INCR + EXPIRE or Lua scripts. Per API key/IP. Return 429 with Retry-After. Consider multi-region counters with eventual sync.",
            "Pick algorithm after clarifying burst vs steady limits.",
            ["system-design", "rate-limiting"],
        ),
    ],
    "behavioral": [
        _open(
            "STAR: Conflict with Teammate",
            "behavioral",
            "medium",
            "behavioral",
            "Tell me about a conflict with a teammate and how you resolved it. Use STAR.",
            "Situation: sprint deadline, design disagreement. Task: deliver feature without burning bridges. Action: schedule 1:1, listen, propose data-driven spike, align on criteria, ship compromise. Result: feature on time, improved working agreement documented.",
            "Be specific; end with measurable outcome and learning.",
            ["behavioral", "star", "conflict"],
        ),
        _open(
            "STAR: Failure and Learning",
            "behavioral",
            "medium",
            "behavioral",
            "Describe a time you failed. What did you change afterward?",
            "Situation: missed a critical bug in release. Task: own the impact. Action: postmortem, added checklist + canary tests, pair-reviewed risky PRs. Result: zero similar incidents next quarter; team adopted checklist.",
            "Ownership + systemic fix beats blaming.",
            ["behavioral", "star", "failure"],
        ),
        _open(
            "Why This Company?",
            "behavioral",
            "easy",
            "behavioral",
            "Why do you want to work here? Structure a 60-second answer.",
            "1) Specific product/mission pull. 2) Match of role focus to your strengths with evidence. 3) Growth path and how you'll contribute in first 90 days.",
            "Avoid generic praise; cite concrete work of theirs you admire.",
            ["behavioral", "motivation"],
        ),
    ],
    "oop": [
        _mcq(
            "OOP Pillars",
            "oop",
            "easy",
            "Which is NOT one of the four main OOP pillars?",
            ["Compilation", "Encapsulation", "Inheritance", "Polymorphism"],
            0,
            "Pillars: encapsulation, inheritance, polymorphism, abstraction.",
            ["oop", "basics"],
        ),
        _open(
            "Overloading vs Overriding",
            "oop",
            "medium",
            "mcq",
            "Explain method overloading vs overriding with a short example.",
            "Overloading: same name, different parameter list, compile-time (same class). Overriding: subclass redefines parent method, runtime polymorphism; signature must match.",
            "Java/C++ interview staple.",
            ["oop", "polymorphism"],
        ),
    ],
    "operating-systems": [
        _mcq(
            "Deadlock Conditions",
            "operating-systems",
            "medium",
            "Which is NOT a necessary condition for deadlock?",
            ["Mutual exclusion is optional always", "Hold and wait", "No preemption", "Circular wait"],
            0,
            "Coffman conditions: mutual exclusion, hold-and-wait, no preemption, circular wait.",
            ["os", "deadlock"],
        ),
        _open(
            "Process Scheduling",
            "operating-systems",
            "medium",
            "mcq",
            "Compare round-robin and shortest-job-first scheduling.",
            "RR: fair time slices, good response time, context-switch overhead. SJF: optimal average wait if lengths known, but starvation risk for long jobs and hard to estimate burst.",
            "Mention starvation and aging.",
            ["os", "scheduling"],
        ),
    ],
    "devops": [
        _mcq(
            "CI/CD Pipeline Purpose",
            "devops",
            "easy",
            "What does CI primarily automate?",
            [
                "Build and test on every change",
                "Writing product requirements",
                "UI mockups",
                "Payroll",
            ],
            0,
            "Continuous integration = frequent build+test on commits/PRs.",
            ["devops", "ci"],
        ),
        _open(
            "Containers vs VMs",
            "devops",
            "medium",
            "mcq",
            "Compare containers and virtual machines for deployment.",
            "VMs virtualize hardware (guest OS, heavier, stronger isolation). Containers share host kernel (lightweight, fast start, weaker isolation). Use containers for microservices density; VMs when full OS/legacy needed.",
            "Density and startup time are the usual trade-offs.",
            ["devops", "containers"],
        ),
        _mcq(
            "Blue-Green Deployments",
            "devops",
            "medium",
            "Blue-green deployment mainly provides:",
            [
                "Near-zero downtime rollback by switching traffic",
                "Automatic database migrations only",
                "Local dev environment",
                "Code review automation",
            ],
            0,
            "Keep two environments; switch traffic for instant rollback.",
            ["devops", "deployment"],
        ),
    ],
    "git": [
        _mcq(
            "Git Merge vs Rebase",
            "git",
            "medium",
            "What is a key risk of rebasing a shared branch?",
            [
                "Rewrites history and can break collaborators",
                "Deletes remote branches automatically",
                "Converts Git to SVN",
                "Removes all tags",
            ],
            0,
            "Rebase rewrites commits; avoid on branches others use.",
            ["git", "workflow"],
        ),
        _open(
            "Recover a Lost Commit",
            "git",
            "medium",
            "mcq",
            "You accidentally reset --hard. How do you recover the last commit?",
            "git reflog → find commit hash → git reset --hard <hash> or git cherry-pick / git switch -c branch <hash>.",
            "reflog is the safety net.",
            ["git", "recovery"],
        ),
    ],
    "machine-learning": [
        _mcq(
            "Bias-Variance Tradeoff",
            "machine-learning",
            "medium",
            "A model has high training error and high test error. What does this suggest?",
            [
                "High bias (underfitting)",
                "High variance (overfitting)",
                "Perfect fit",
                "Data leakage always",
            ],
            0,
            "High error on both train and test → underfitting / high bias.",
            ["ml", "bias-variance"],
        ),
        _open(
            "Overfitting Remedies",
            "machine-learning",
            "easy",
            "mcq",
            "List three techniques to reduce overfitting.",
            "More data, regularization (L1/L2), dropout, early stopping, simpler model, cross-validation, feature selection, data augmentation.",
            "Name technique + one-line why.",
            ["ml", "regularization"],
        ),
    ],
    "cs-fundamentals": [
        _mcq(
            "Big-O of Binary Search",
            "cs-fundamentals",
            "easy",
            "Time complexity of binary search on a sorted array of n elements?",
            ["O(log n)", "O(n)", "O(n log n)", "O(1)"],
            0,
            "Search space halves each step.",
            ["algorithms", "complexity"],
        ),
        _mcq(
            "Stack vs Queue",
            "cs-fundamentals",
            "easy",
            "A stack is:",
            ["LIFO", "FIFO", "Priority-based always", "Random access array"],
            0,
            "Stack LIFO; queue FIFO.",
            ["data-structures"],
        ),
    ],
    "arrays": [
        # Ensure coding weeks still have bank coverage when only non-seed arrays exist
    ],
}


def questions_for_topic(topic: str, limit: int = 6) -> List[Dict[str, Any]]:
    key = normalize_topic(topic)
    raw = (topic or "").strip().lower().replace("_", "-")
    items: List[Dict[str, Any]] = []
    # Prefer the exact bank key when present (bash, linux, ...)
    if key in TOPIC_BANK:
        items.extend(TOPIC_BANK[key])
    if raw and raw != key and raw in TOPIC_BANK:
        items.extend(TOPIC_BANK[raw])
    # Alias expansion when neither key nor raw has a dedicated bank bucket
    if not items:
        for alias in topic_aliases_for(topic):
            if alias in TOPIC_BANK:
                items.extend(TOPIC_BANK[alias])
                break
    # de-dupe by title
    seen = set()
    out: List[Dict[str, Any]] = []
    for item in items:
        t = item["title"]
        if t in seen:
            continue
        seen.add(t)
        out.append(dict(item))
        if len(out) >= limit:
            break
    return out


def known_bank_topics() -> List[str]:
    return sorted(TOPIC_BANK.keys())
