-- Placement topic question bank
-- Ensures Linux/networking/SQL/system-design/behavioral weeks have real
-- topic-matched practice instead of random coding fillers.

INSERT INTO questions (
  title, topic, difficulty, type, description, constraints, examples,
  starter_code, solution, explanation, time_limit_minutes, tags, source, verified
)
SELECT * FROM (VALUES
  (
    'Linux Filesystem Hierarchy', 'linux', 'easy', 'mcq',
    'Which directory hierarchy standard is used by Linux? Select the best answer.',
    'Choose one option.',
    '[{"options": ["/etc stores system configuration files", "/home stores user home directories only under /root", "/bin is for kernel modules only", "/var stores temporary files exclusively"], "answer": "A", "explanation": "FHS: /etc=config, /home=user homes, /var=variable data, /bin=essential binaries."}]'::jsonb,
    '{}'::jsonb,
    'A. /etc stores system configuration files',
    'FHS (Filesystem Hierarchy Standard) defines standard directories on Linux.',
    10, ARRAY['linux','filesystem','fhs'], 'seeded', TRUE
  ),
  (
    'Linux Permissions', 'linux', 'medium', 'mcq',
    'A file has mode 754. What does the owner permission mean?',
    'Choose one option.',
    '[{"options": ["rwx — read, write, execute", "r-- — read only", "rw- — read and write", "--- — no permissions"], "answer": "A", "explanation": "7 = rwx for owner. 5 = r-x for group, 4 = r-- for others."}]'::jsonb,
    '{}'::jsonb,
    'A. rwx — read, write, execute',
    'Octal permissions: 7=rwx, 5=r-x, 4=r--.',
    10, ARRAY['linux','permissions','chmod'], 'seeded', TRUE
  ),
  (
    'Process vs Thread', 'linux', 'medium', 'mcq',
    'Which statement about Linux processes and threads is correct?',
    'Choose one option.',
    '[{"options": ["Threads share the same address space; processes do not", "Processes always share memory with threads", "Threads cannot be scheduled independently", "Processes cannot communicate at all"], "answer": "A", "explanation": "Threads share process address space; processes have separate address spaces and communicate via IPC."}]'::jsonb,
    '{}'::jsonb,
    'A. Threads share the same address space; processes do not',
    'Key OS interview distinction.',
    15, ARRAY['linux','processes','threads'], 'seeded', TRUE
  ),
  (
    'Explain Linux Boot Process', 'linux', 'medium', 'system-design',
    'Walk through the Linux boot process from power-on to login prompt. Mention BIOS/UEFI, bootloader, kernel, init/systemd.',
    'Write or speak a structured ordered answer. Compare with the model answer.',
    '[]'::jsonb,
    '{}'::jsonb,
    '1) Firmware (BIOS/UEFI) POST and device init. 2) Bootloader (GRUB) loads kernel + initramfs. 3) Kernel initializes hardware and mounts rootfs. 4) Init system (systemd) starts services and reaches multi-user/graphical target.',
    'Interviewers expect a clear ordered narrative with component names.',
    20, ARRAY['linux','boot','systemd'], 'seeded', TRUE
  ),
  (
    'Linux Signals: SIGTERM vs SIGKILL', 'linux', 'hard', 'mcq',
    'Describe SIGKILL vs SIGTERM. When would you use each when stopping a stuck service?',
    'Write a short structured answer, then compare with the model answer.',
    '[]'::jsonb,
    '{}'::jsonb,
    'SIGTERM (15) asks the process to terminate gracefully (cleanup). SIGKILL (9) cannot be caught/ignored and forces kill. Prefer SIGTERM first; use SIGKILL only if the process ignores SIGTERM.',
    'Graceful shutdown first; force kill is last resort.',
    15, ARRAY['linux','signals','ops'], 'seeded', TRUE
  ),
  (
    'Linux Disk and Inodes', 'linux', 'medium', 'mcq',
    'A Linux filesystem is full but df -h shows free space. What is a likely cause?',
    'Choose one option.',
    '[{"options": ["Too many small files exhausting inodes", "CPU throttling", "Missing DNS resolver", "Wrong timezone"], "answer": "A", "explanation": "Inodes can be exhausted while blocks remain free. Check with df -i."}]'::jsonb,
    '{}'::jsonb,
    'A. Too many small files exhausting inodes',
    'df -i reports inode usage separately from block usage.',
    10, ARRAY['linux','disk','inodes'], 'seeded', TRUE
  ),
  (
    'Linux Troubleshooting Commands', 'linux', 'easy', 'mcq',
    'Which commands would you use to troubleshoot connectivity: check IP, open ports, and reachability?',
    'Write the command set you would use.',
    '[]'::jsonb,
    '{}'::jsonb,
    'ip addr / ifconfig (IP), ss -tulpn or netstat (listen ports), ping (reachability), traceroute/path (path), dig/nslookup (DNS).',
    'Structured troubleshooting wins interviews.',
    15, ARRAY['linux','networking','troubleshooting'], 'seeded', TRUE
  ),
  (
    'Linux Users and Groups', 'linux', 'easy', 'mcq',
    'Which file stores user account information in Linux?',
    'Choose one option.',
    '[{"options": ["/etc/passwd", "/etc/hosts", "/etc/resolv.conf", "/etc/issue"], "answer": "A", "explanation": "/etc/passwd has user entries; passwords live in /etc/shadow."}]'::jsonb,
    '{}'::jsonb,
    'A. /etc/passwd',
    'Account database vs password hash file.',
    10, ARRAY['linux','users','security'], 'seeded', TRUE
  ),
  (
    'Bash Script Arguments', 'linux', 'easy', 'mcq',
    'In a bash script, how do you read a command-line argument?',
    'Choose one option.',
    '[{"options": ["$1, $2, ...", "$@", "only via env vars", "arguments are not supported"], "answer": "A", "explanation": "$1 is first arg; $@ is all args; $0 is script name."}]'::jsonb,
    '{}'::jsonb,
    'A. $1, $2, ...',
    'POSIX shell positional parameters.',
    10, ARRAY['bash','scripting'], 'seeded', TRUE
  ),
  (
    'Find Largest Log Files', 'linux', 'medium', 'mcq',
    'How would you list the 10 largest files under /var/log recursively?',
    'Write the command pipeline.',
    '[]'::jsonb,
    '{}'::jsonb,
    'find /var/log -type f -printf ''%s %p\n'' | sort -nr | head -10  (or du -ah /var/log | sort -hr | head)',
    'Find + sort by size + head is the expected pattern.',
    15, ARRAY['bash','find','logs'], 'seeded', TRUE
  ),
  (
    'OSI Model Layers', 'networking', 'easy', 'mcq',
    'Which OSI layer is responsible for end-to-end reliability and flow control?',
    'Choose one option.',
    '[{"options": ["Transport (Layer 4)", "Network (Layer 3)", "Data Link (Layer 2)", "Application (Layer 7)"], "answer": "A", "explanation": "TCP/UDP live at transport; routing at network; Ethernet at data link."}]'::jsonb,
    '{}'::jsonb,
    'A. Transport (Layer 4)',
    'Classic OSI interview question.',
    10, ARRAY['networking','osi'], 'seeded', TRUE
  ),
  (
    'TCP vs UDP', 'networking', 'medium', 'mcq',
    'When is UDP preferred over TCP?',
    'Choose one option.',
    '[{"options": ["Low-latency loss-tolerant traffic (DNS, video, gaming)", "When you need guaranteed ordered delivery always", "For filesystem mounts only", "When encryption is required only"], "answer": "A", "explanation": "UDP trades reliability for lower latency; TCP guarantees order/reliability."}]'::jsonb,
    '{}'::jsonb,
    'A. Low-latency loss-tolerant traffic (DNS, video, gaming)',
    'Reliability vs latency trade-off.',
    10, ARRAY['networking','tcp','udp'], 'seeded', TRUE
  ),
  (
    'HTTP Status Codes', 'networking', 'easy', 'mcq',
    'Which status code means the client sent a bad request (syntax/validation)?',
    'Choose one option.',
    '[{"options": ["400", "401", "403", "500"], "answer": "A", "explanation": "400 Bad Request; 401 auth; 403 forbidden; 500 server error."}]'::jsonb,
    '{}'::jsonb,
    'A. 400',
    'HTTP fundamentals.',
    10, ARRAY['http','networking'], 'seeded', TRUE
  ),
  (
    'Debug High Latency', 'networking', 'hard', 'system-design',
    'Users report high latency to your API. Walk through a network troubleshooting plan.',
    'Structure: isolate network vs app layer with concrete checks.',
    '[]'::jsonb,
    '{}'::jsonb,
    '1) Check client→edge RTT (ping/traceroute). 2) Check DNS resolution time. 3) Check TLS handshake. 4) Check server app metrics and DB queries. 5) Check packet loss/jitter and ISP path. 6) Compare regions/CDN. Isolate network vs app layer.',
    'Layered isolation is key.',
    25, ARRAY['networking','latency','debugging'], 'seeded', TRUE
  ),
  (
    'DNS Resolution', 'networking', 'medium', 'mcq',
    'What does DNS primarily do?',
    'Choose one option.',
    '[{"options": ["Translate domain names to IP addresses", "Encrypt HTTP traffic", "Allocate CPU cores", "Compile source code"], "answer": "A", "explanation": "DNS maps names to IPs (and other records)."}]'::jsonb,
    '{}'::jsonb,
    'A. Translate domain names to IP addresses',
    'Name resolution fundamentals.',
    10, ARRAY['networking','dns'], 'seeded', TRUE
  ),
  (
    'SQL Joins', 'sql', 'easy', 'mcq',
    'Which JOIN returns only rows with matching keys in both tables?',
    'Choose one option.',
    '[{"options": ["INNER JOIN", "LEFT JOIN", "FULL OUTER JOIN", "CROSS JOIN"], "answer": "A", "explanation": "INNER requires matches on both sides."}]'::jsonb,
    '{}'::jsonb,
    'A. INNER JOIN',
    'Join semantics.',
    10, ARRAY['sql','joins'], 'seeded', TRUE
  ),
  (
    'Indexing Trade-offs', 'databases', 'medium', 'mcq',
    'What is a primary trade-off of adding a B-tree index?',
    'Choose one option.',
    '[{"options": ["Faster reads, slower writes and more storage", "Slower reads, faster writes", "No trade-off", "Disables transactions"], "answer": "A", "explanation": "Indexes speed lookups but cost insert/update maintenance and space."}]'::jsonb,
    '{}'::jsonb,
    'A. Faster reads, slower writes and more storage',
    'Classic DB interview trade-off.',
    10, ARRAY['databases','indexes'], 'seeded', TRUE
  ),
  (
    'Normalization 1NF 2NF 3NF', 'databases', 'medium', 'system-design',
    'Explain 1NF, 2NF, and 3NF with a short example.',
    'Write a compact explanation with an example.',
    '[]'::jsonb,
    '{}'::jsonb,
    '1NF: atomic columns, no repeating groups. 2NF: 1NF + no partial dependency on part of a composite key. 3NF: 2NF + no transitive dependency (non-key attributes depend only on the key).',
    'Example: student_id → dept_name → dept_head violates 3NF if dept_head depends on dept_name not student_id.',
    20, ARRAY['databases','normalization'], 'seeded', TRUE
  ),
  (
    'Transactions ACID', 'databases', 'medium', 'mcq',
    'Which property ensures a transaction either fully completes or has no effect?',
    'Choose one option.',
    '[{"options": ["Atomicity", "Isolation", "Durability", "Consistency"], "answer": "A", "explanation": "Atomicity = all-or-nothing."}]'::jsonb,
    '{}'::jsonb,
    'A. Atomicity',
    'ACID acronym interview staple.',
    10, ARRAY['databases','acid'], 'seeded', TRUE
  ),
  (
    'Group-By Spend Query', 'sql', 'medium', 'sql',
    'Table orders(id, customer_id, amount, created_at). Write SQL for total spend per customer for 2024, only customers with spend > 1000.',
    'Return customer_id and total_spend ordered by spend desc.',
    '[]'::jsonb,
    '{}'::jsonb,
    'SELECT customer_id, SUM(amount) AS total_spend FROM orders WHERE created_at >= ''2024-01-01'' AND created_at < ''2025-01-01'' GROUP BY customer_id HAVING SUM(amount) > 1000 ORDER BY total_spend DESC;',
    'WHERE filters rows; HAVING filters groups after aggregation.',
    20, ARRAY['sql','aggregation'], 'seeded', TRUE
  ),
  (
    'WHERE vs HAVING', 'sql', 'easy', 'mcq',
    'WHERE and HAVING differ mainly because:',
    'Choose one option.',
    '[{"options": ["WHERE filters rows before aggregation; HAVING filters groups after", "HAVING is always faster", "WHERE only works on views", "They are interchangeable"], "answer": "A", "explanation": "Classic aggregation filter distinction."}]'::jsonb,
    '{}'::jsonb,
    'A. WHERE filters rows before aggregation; HAVING filters groups after',
    'SQL interview classic.',
    10, ARRAY['sql','aggregation'], 'seeded', TRUE
  ),
  (
    'Second Highest Salary', 'sql', 'medium', 'sql',
    'Write SQL to find the second highest distinct salary from table employees(salary).',
    'Use DISTINCT or DENSE_RANK.',
    '[]'::jsonb,
    '{}'::jsonb,
    'SELECT DISTINCT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 1;  -- or DENSE_RANK() over (ORDER BY salary DESC) = 2',
    'DISTINCT avoids duplicate salaries counting as separate ranks incorrectly depending on requirement.',
    15, ARRAY['sql','interview'], 'seeded', TRUE
  ),
  (
    'Design a URL Shortener', 'system-design', 'medium', 'system-design',
    'Design a URL shortening service like bit.ly. Cover APIs, storage, scaling, and collisions.',
    'Clarify requirements, then propose API, storage, and scale-out plan.',
    '[]'::jsonb,
    '{}'::jsonb,
    'API: POST /shorten {url} → code; GET /{code} → 301. Storage: key(code)→url; generate unique codes (base62 counter or hash). Scale: cache hot redirects, DB replication, CDN for reads. Collisions: check unique index / retry. Analytics optional via async events.',
    'Clarify requirements first (read/write ratio, TTL, custom aliases).',
    30, ARRAY['system-design','shortener'], 'seeded', TRUE
  ),
  (
    'Design a Chat System', 'system-design', 'hard', 'system-design',
    'Design WhatsApp-like messaging. Focus on delivery, ordering, and presence.',
    'Cover fan-out, ordering, ACKs, offline queue.',
    '[]'::jsonb,
    '{}'::jsonb,
    'Clients → gateway → message service; store messages; fan-out to recipients. Use sequences for ordering per conversation, ACKs for delivery, WebSocket/SSE for real-time. Presence via heartbeat. Offline queue + push. Shard by user_id/conversation_id.',
    'Trade-offs: push vs pull, consistency vs availability.',
    35, ARRAY['system-design','messaging'], 'seeded', TRUE
  ),
  (
    'Rate Limiter Design', 'system-design', 'medium', 'system-design',
    'Design a distributed rate limiter for a public API.',
    'Pick an algorithm after clarifying burst vs steady limits.',
    '[]'::jsonb,
    '{}'::jsonb,
    'Token bucket or sliding window. Central store: Redis INCR + EXPIRE or Lua scripts. Per API key/IP. Return 429 with Retry-After. Consider multi-region counters with eventual sync.',
    'Mention failure modes and clock skew.',
    25, ARRAY['system-design','rate-limiting'], 'seeded', TRUE
  ),
  (
    'STAR Conflict with Teammate', 'behavioral', 'medium', 'behavioral',
    'Tell me about a conflict with a teammate and how you resolved it. Use STAR.',
    'Situation, Task, Action, Result — be specific with an outcome.',
    '[]'::jsonb,
    '{}'::jsonb,
    'Situation: sprint deadline, design disagreement. Task: deliver feature without burning bridges. Action: schedule 1:1, listen, propose data-driven spike, align on criteria, ship compromise. Result: feature on time, improved working agreement documented.',
    'Be specific; end with measurable outcome and learning.',
    15, ARRAY['behavioral','star','conflict'], 'seeded', TRUE
  ),
  (
    'STAR Failure and Learning', 'behavioral', 'medium', 'behavioral',
    'Describe a time you failed. What did you change afterward?',
    'Emphasize ownership and systemic fix.',
    '[]'::jsonb,
    '{}'::jsonb,
    'Situation: missed a critical bug in release. Task: own the impact. Action: postmortem, added checklist + canary tests, pair-reviewed risky PRs. Result: zero similar incidents next quarter; team adopted checklist.',
    'Ownership + systemic fix beats blaming.',
    15, ARRAY['behavioral','star','failure'], 'seeded', TRUE
  ),
  (
    'Why This Company', 'behavioral', 'easy', 'behavioral',
    'Why do you want to work here? Structure a 60-second answer.',
    '1) Product pull 2) Role fit evidence 3) First-90-days contribution.',
    '[]'::jsonb,
    '{}'::jsonb,
    '1) Specific product/mission pull. 2) Match of role focus to your strengths with evidence. 3) Growth path and how you will contribute in first 90 days.',
    'Avoid generic praise; cite concrete work of theirs you admire.',
    10, ARRAY['behavioral','motivation'], 'seeded', TRUE
  ),
  (
    'OOP Pillars', 'oop', 'easy', 'mcq',
    'Which is NOT one of the four main OOP pillars?',
    'Choose one option.',
    '[{"options": ["Compilation", "Encapsulation", "Inheritance", "Polymorphism"], "answer": "A", "explanation": "Pillars: encapsulation, inheritance, polymorphism, abstraction."}]'::jsonb,
    '{}'::jsonb,
    'A. Compilation',
    'OOP fundamentals.',
    10, ARRAY['oop','basics'], 'seeded', TRUE
  ),
  (
    'Overloading vs Overriding', 'oop', 'medium', 'mcq',
    'Explain method overloading vs overriding with a short example.',
    'Write a compact comparison.',
    '[]'::jsonb,
    '{}'::jsonb,
    'Overloading: same name, different parameter list, compile-time (same class). Overriding: subclass redefines parent method, runtime polymorphism; signature must match.',
    'Java/C++ interview staple.',
    15, ARRAY['oop','polymorphism'], 'seeded', TRUE
  ),
  (
    'Deadlock Conditions', 'operating-systems', 'medium', 'mcq',
    'Which is NOT a necessary condition for deadlock?',
    'Choose one option.',
    '[{"options": ["Mutual exclusion is optional always", "Hold and wait", "No preemption", "Circular wait"], "answer": "A", "explanation": "Coffman conditions: mutual exclusion, hold-and-wait, no preemption, circular wait."}]'::jsonb,
    '{}'::jsonb,
    'A. Mutual exclusion is optional always',
    'Coffman conditions.',
    12, ARRAY['os','deadlock'], 'seeded', TRUE
  ),
  (
    'Process Scheduling RR vs SJF', 'operating-systems', 'medium', 'mcq',
    'Compare round-robin and shortest-job-first scheduling.',
    'Mention starvation and aging.',
    '[]'::jsonb,
    '{}'::jsonb,
    'RR: fair time slices, good response time, context-switch overhead. SJF: optimal average wait if lengths known, but starvation risk for long jobs and hard to estimate burst.',
    'Mention starvation and aging.',
    15, ARRAY['os','scheduling'], 'seeded', TRUE
  ),
  (
    'CI Pipeline Purpose', 'devops', 'easy', 'mcq',
    'What does CI primarily automate?',
    'Choose one option.',
    '[{"options": ["Build and test on every change", "Writing product requirements", "UI mockups", "Payroll"], "answer": "A", "explanation": "Continuous integration = frequent build+test on commits/PRs."}]'::jsonb,
    '{}'::jsonb,
    'A. Build and test on every change',
    'CI/CD terminology.',
    8, ARRAY['devops','ci'], 'seeded', TRUE
  ),
  (
    'Containers vs VMs', 'devops', 'medium', 'mcq',
    'Compare containers and virtual machines for deployment.',
    'Focus on density and isolation trade-offs.',
    '[]'::jsonb,
    '{}'::jsonb,
    'VMs virtualize hardware (guest OS, heavier, stronger isolation). Containers share host kernel (lightweight, fast start, weaker isolation). Use containers for microservices density; VMs when full OS/legacy needed.',
    'Density and startup time are the usual trade-offs.',
    15, ARRAY['devops','containers'], 'seeded', TRUE
  ),
  (
    'Blue-Green Deployments', 'devops', 'medium', 'mcq',
    'Blue-green deployment mainly provides:',
    'Choose one option.',
    '[{"options": ["Near-zero downtime rollback by switching traffic", "Automatic database migrations only", "Local dev environment", "Code review automation"], "answer": "A", "explanation": "Keep two environments; switch traffic for instant rollback."}]'::jsonb,
    '{}'::jsonb,
    'A. Near-zero downtime rollback by switching traffic',
    'Deployment strategies.',
    12, ARRAY['devops','deployment'], 'seeded', TRUE
  ),
  (
    'Git Merge vs Rebase', 'git', 'medium', 'mcq',
    'What is a key risk of rebasing a shared branch?',
    'Choose one option.',
    '[{"options": ["Rewrites history and can break collaborators", "Deletes remote branches automatically", "Converts Git to SVN", "Removes all tags"], "answer": "A", "explanation": "Rebase rewrites commits; avoid on branches others use."}]'::jsonb,
    '{}'::jsonb,
    'A. Rewrites history and can break collaborators',
    'Git workflow safety.',
    10, ARRAY['git','workflow'], 'seeded', TRUE
  ),
  (
    'Recover a Lost Commit', 'git', 'medium', 'mcq',
    'You accidentally reset --hard. How do you recover the last commit?',
    'Name the command.',
    '[]'::jsonb,
    '{}'::jsonb,
    'git reflog → find commit hash → git reset --hard <hash> or git switch -c branch <hash>.',
    'reflog is the safety net.',
    12, ARRAY['git','recovery'], 'seeded', TRUE
  ),
  (
    'Bias-Variance Tradeoff', 'machine-learning', 'medium', 'mcq',
    'A model has high training error and high test error. What does this suggest?',
    'Choose one option.',
    '[{"options": ["High bias (underfitting)", "High variance (overfitting)", "Perfect fit", "Data leakage always"], "answer": "A", "explanation": "High error on both train and test → underfitting / high bias."}]'::jsonb,
    '{}'::jsonb,
    'A. High bias (underfitting)',
    'ML fundamentals.',
    12, ARRAY['ml','bias-variance'], 'seeded', TRUE
  ),
  (
    'Overfitting Remedies', 'machine-learning', 'easy', 'mcq',
    'List three techniques to reduce overfitting.',
    'Write three concrete techniques.',
    '[]'::jsonb,
    '{}'::jsonb,
    'More data, regularization (L1/L2), dropout, early stopping, simpler model, cross-validation, feature selection, data augmentation.',
    'Name technique + one-line why.',
    12, ARRAY['ml','regularization'], 'seeded', TRUE
  ),
  (
    'Big-O of Binary Search', 'cs-fundamentals', 'easy', 'mcq',
    'Time complexity of binary search on a sorted array of n elements?',
    'Choose one option.',
    '[{"options": ["O(log n)", "O(n)", "O(n log n)", "O(1)"], "answer": "A", "explanation": "Search space halves each step."}]'::jsonb,
    '{}'::jsonb,
    'A. O(log n)',
    'Complexity basics.',
    8, ARRAY['algorithms','complexity'], 'seeded', TRUE
  ),
  (
    'Stack vs Queue', 'cs-fundamentals', 'easy', 'mcq',
    'A stack is:',
    'Choose one option.',
    '[{"options": ["LIFO", "FIFO", "Priority-based always", "Random access array"], "answer": "A", "explanation": "Stack LIFO; queue FIFO."}]'::jsonb,
    '{}'::jsonb,
    'A. LIFO',
    'Data structure basics.',
    8, ARRAY['data-structures'], 'seeded', TRUE
  )
) AS v(title, topic, difficulty, type, description, constraints, examples,
      starter_code, solution, explanation, time_limit_minutes, tags, source, verified)
WHERE NOT EXISTS (
  SELECT 1 FROM questions q WHERE q.title = v.title
);
