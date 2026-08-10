"""Deterministic, rule-based content generation.

Used as an automatic fallback when no cloud AI provider is configured or
reachable. Every generator produces REAL content derived from the user's own
data (document text, quiz history, topics) -- never fabricated statistics.
"""
import re
import random
import hashlib

from .provider import AIProvider

# Curated knowledge bank: real, factual sentences for common study topics.
# Used to enrich thin contexts so quiz/flashcard generation works offline.
_KNOWLEDGE: dict[str, list[str]] = {
    "python": [
        "Python is a high-level, interpreted programming language known for its readable syntax.",
        "Python uses indentation to define blocks of code instead of braces or keywords.",
        "Python supports both procedural and object-oriented programming paradigms.",
        "In Python, variables are dynamically typed and do not need explicit type declarations.",
        "The Python standard library includes modules for files, JSON, HTTP, and math.",
    ],
    "loops": [
        "A loop is a control structure that repeats a block of code while a condition holds.",
        "The Python for loop iterates over the elements of a sequence such as a list or string.",
        "The Python while loop repeats as long as its boolean condition evaluates to True.",
        "The break statement exits the nearest loop immediately, while continue skips to the next iteration.",
        "An infinite loop occurs when the loop's exit condition never becomes false.",
    ],
    "recursion": [
        "Recursion is a technique where a function calls itself to solve smaller subproblems.",
        "Every recursive function needs a base case that stops further calls.",
        "The factorial of n can be defined recursively as n times the factorial of n minus one.",
        "Recursion uses the call stack, so deep recursion can cause a stack overflow.",
        "A recursive solution can often be converted to an equivalent iterative solution.",
    ],
    "functions": [
        "A function is a named, reusable block of code that performs a specific task.",
        "Functions accept parameters and can return a value to their caller.",
        "Python functions are defined with the def keyword followed by a name and parameter list.",
        "Default argument values in Python functions are evaluated only once at definition time.",
        "Scope rules state that variables defined inside a function are local to it.",
    ],
    "oop": [
        "Object-oriented programming organizes code into objects that hold data and behavior.",
        "A class is a blueprint from which objects are instantiated.",
        "Encapsulation hides internal state and exposes controlled access through methods.",
        "Inheritance lets a class reuse and extend the behavior of a parent class.",
        "Polymorphism allows the same interface to behave differently across classes.",
    ],
    "dbms": [
        "A database management system (DBMS) stores, organizes and retrieves data efficiently.",
        "A relational DBMS stores data in tables linked by keys and supports SQL queries.",
        "ACID stands for atomicity, consistency, isolation and durability of transactions.",
        "Normalization reduces data redundancy and prevents update anomalies.",
        "The primary key uniquely identifies each row in a relational table.",
    ],
    "normalization": [
        "Normalization organizes a relational schema to minimize redundancy and inconsistency.",
        "First normal form requires every column to hold atomic, single values.",
        "Second normal form removes partial dependencies on part of a composite key.",
        "Third normal form removes transitive dependencies between non-key attributes.",
        "Boyce-Codd normal form requires every determinant to be a candidate key.",
    ],
    "sql": [
        "SQL is the standard language for querying and manipulating relational databases.",
        "The SELECT statement retrieves columns from one or more tables.",
        "JOIN combines rows from two tables based on a related column between them.",
        "The GROUP BY clause groups rows that share the same values into summary rows.",
        "A WHERE clause filters rows before grouping, and HAVING filters groups afterward.",
    ],
    "joins": [
        "An INNER JOIN returns only the rows with matching keys in both tables.",
        "A LEFT JOIN returns every row from the left table and matching rows from the right.",
        "A RIGHT JOIN returns every row from the right table and matching rows from the left.",
        "A FULL OUTER JOIN returns all rows from both tables when they have a match.",
        "A self-join joins a table to itself, often using table aliases.",
    ],
    "transactions": [
        "A transaction is a sequence of database operations executed as one unit.",
        "Atomicity guarantees a transaction either fully commits or fully rolls back.",
        "Isolation keeps concurrent transactions from seeing each other's partial changes.",
        "Durability ensures committed changes survive system failures.",
        "The SQL statements COMMIT and ROLLBACK end a transaction successfully or undo it.",
    ],
    "indexing": [
        "A database index is a data structure that speeds up data retrieval queries.",
        "B-tree indexes balance insert performance and search performance.",
        "A clustered index determines the physical order of table rows.",
        "Indexes reduce I/O but add overhead on INSERT, UPDATE and DELETE operations.",
        "A primary key is automatically indexed in most database systems.",
    ],
    "machine learning": [
        "Machine learning builds models that learn patterns from data without explicit rules.",
        "Supervised learning trains on labeled examples to predict future outputs.",
        "Unsupervised learning finds hidden structure in unlabeled data.",
        "Model evaluation splits data into training and test sets to measure generalization.",
        "Overfitting happens when a model learns noise instead of the true pattern.",
    ],
    "regression": [
        "Regression predicts a continuous numeric output from input features.",
        "Linear regression fits a line that minimizes the sum of squared errors.",
        "The cost function in regression measures the average prediction error.",
        "Gradient descent iteratively adjusts weights to minimize the cost function.",
        "R-squared measures how well a regression model explains the variance in the data.",
    ],
    "classification": [
        "Classification assigns inputs to one of a set of discrete categories.",
        "Logistic regression models the probability of a binary outcome.",
        "A decision tree splits data on features to make classification decisions.",
        "Precision and recall measure the quality of a classifier on imbalanced data.",
        "The confusion matrix summarizes true positives, true negatives and errors.",
    ],
    "neural networks": [
        "A neural network is composed of layers of artificial neurons with weighted connections.",
        "The activation function introduces non-linearity into a neuron's output.",
        "Backpropagation computes gradients that train the network by adjusting weights.",
        "A deep network has multiple hidden layers between input and output.",
        "Loss functions such as cross-entropy measure how wrong a network's predictions are.",
    ],
    "clustering": [
        "Clustering groups similar data points without using labels.",
        "K-means assigns points to the nearest of k cluster centroids iteratively.",
        "The elbow method chooses k by plotting within-cluster variance against k.",
        "Hierarchical clustering builds a tree of nested clusters.",
        "Silhouette score measures how similar a point is to its own cluster versus others.",
    ],
    "data structures": [
        "A data structure is an organized way to store and manage data efficiently.",
        "Time complexity describes how an operation's cost grows with input size.",
        "Big-O notation expresses the worst-case growth rate of an algorithm.",
        "Choosing the right data structure can change an operation from O(n) to O(log n).",
        "Abstract data types specify behavior, not a particular implementation.",
    ],
    "arrays": [
        "An array stores elements of the same type in contiguous memory locations.",
        "Array elements are accessed in constant time using their index.",
        "Inserting into the middle of a fixed-size array shifts all later elements.",
        "A dynamic array resizes itself when its capacity is reached.",
        "Two-dimensional arrays model grids and matrices.",
    ],
    "linked lists": [
        "A linked list stores elements in nodes where each node points to the next.",
        "Linked lists allow constant-time insertion and deletion at known positions.",
        "A singly linked list supports traversal in only one direction.",
        "A doubly linked list stores pointers in both directions for easy navigation.",
        "Linked lists use more memory than arrays because each node stores a pointer.",
    ],
    "trees": [
        "A tree is a hierarchical structure with a root node and child nodes.",
        "In a binary tree each node has at most two children.",
        "A binary search tree keeps values ordered for fast lookup, insert and delete.",
        "In-order traversal of a binary search tree visits nodes in sorted order.",
        "A balanced tree keeps height near logarithmic to guarantee fast operations.",
    ],
    "graphs": [
        "A graph is a set of vertices connected by edges.",
        "A directed graph has edges with a direction from one vertex to another.",
        "Depth-first search explores a graph by following one branch as far as possible.",
        "Breadth-first search explores a graph level by level using a queue.",
        "Dijkstra's algorithm finds the shortest path between nodes in a weighted graph.",
    ],
    "stacks": [
        "A stack is a last-in-first-out (LIFO) data structure.",
        "Push adds an element to the top of a stack, and pop removes the top element.",
        "Stacks back function calls, undo operations and expression evaluation.",
        "A stack overflow occurs when push exceeds the fixed capacity of a stack.",
        "A stack can be implemented with arrays or linked lists.",
    ],
    "queues": [
        "A queue is a first-in-first-out (FIFO) data structure.",
        "Enqueue adds an element to the back of a queue, and dequeue removes from the front.",
        "Queues model scheduling tasks, printing jobs and breadth-first search.",
        "A circular queue reuses empty slots at the front of the array.",
        "A priority queue removes the element with the highest priority first.",
    ],
    "binary search": [
        "Binary search finds an item in a sorted array by repeatedly halving the range.",
        "Binary search runs in logarithmic time, O(log n).",
        "Binary search compares the target with the middle element each step.",
        "Binary search requires the data to be sorted beforehand.",
        "The two-pointer variant solves many array problems in linear time.",
    ],
    "mathematics": [
        "Algebra manipulates symbols and equations to solve for unknown values.",
        "Calculus studies change through derivatives and accumulation through integrals.",
        "The derivative measures the instantaneous rate of change of a function.",
        "The fundamental theorem of calculus links derivatives and integrals.",
        "Statistics summarizes data with measures of central tendency and spread.",
    ],
    "algebra": [
        "Algebra solves equations using variables and operations.",
        "A quadratic equation has the form ax squared plus bx plus c equals zero.",
        "The quadratic formula solves any quadratic equation.",
        "Linear equations describe straight lines with a constant slope.",
        "Systems of linear equations can be solved by substitution or elimination.",
    ],
    "calculus": [
        "Calculus has two main branches: differential and integral calculus.",
        "The derivative of a function gives its slope at any point.",
        "An integral computes the area under a curve between two bounds.",
        "Limits describe the behavior of a function as the input approaches a value.",
        "Differentiation rules include the power, product and chain rules.",
    ],
    "trigonometry": [
        "Trigonometry studies relationships between angles and sides of triangles.",
        "Sine of an angle is opposite side divided by hypotenuse in a right triangle.",
        "Cosine of an angle is adjacent side divided by hypotenuse.",
        "Tangent of an angle is opposite side divided by adjacent side.",
        "The unit circle defines sine and cosine for all angle measures.",
    ],
    "statistics": [
        "Statistics is the study of collecting, analyzing and interpreting data.",
        "The mean is the sum of values divided by the count of values.",
        "The median is the middle value when data is sorted.",
        "Standard deviation measures the spread of data around the mean.",
        "Correlation measures the strength of a linear relationship between variables.",
    ],
    "probability": [
        "Probability measures the likelihood that an event occurs, from 0 to 1.",
        "The probability of two independent events is the product of their probabilities.",
        "Conditional probability is the probability of an event given another event.",
        "Bayes' theorem relates conditional probabilities of two events.",
        "A random variable maps outcomes of a random experiment to numbers.",
    ],
    "physics": [
        "Physics is the study of matter, energy and their interactions.",
        "Newton's laws of motion describe how forces change motion.",
        "Energy is conserved in isolated systems according to the law of conservation of energy.",
        "Force equals mass times acceleration (F equals m a).",
        "Kinematics describes motion without considering its causes.",
    ],
    "kinematics": [
        "Kinematics describes motion using position, velocity and acceleration.",
        "Velocity is the rate of change of position with respect to time.",
        "Acceleration is the rate of change of velocity with respect to time.",
        "A projectile follows a parabolic path under constant gravity.",
        "The equations of motion relate displacement, velocity, acceleration and time.",
    ],
    "thermodynamics": [
        "Thermodynamics studies heat, work and the transfer of energy.",
        "The first law of thermodynamics states energy cannot be created or destroyed.",
        "The second law states entropy in an isolated system never decreases.",
        "An isothermal process occurs at constant temperature.",
        "The zeroth law of thermodynamics defines thermal equilibrium.",
    ],
    "waves": [
        "A wave transfers energy without transferring matter.",
        "Wavelength is the distance between consecutive identical points on a wave.",
        "Frequency is the number of wave cycles per second, measured in hertz.",
        "The speed of a wave equals its frequency multiplied by its wavelength.",
        "Sound waves are longitudinal, while light waves are transverse.",
    ],
    "electromagnetism": [
        "Electromagnetism studies the interaction of electric and magnetic fields.",
        "Coulomb's law gives the force between two electric charges.",
        "Moving electric charges create magnetic fields.",
        "A changing magnetic field induces an electric current in a conductor.",
        "Maxwell's equations unify electricity and magnetism into one theory.",
    ],
    "newton": [
        "Newton's first law states an object stays at rest or in motion unless acted on by a force.",
        "Newton's second law relates net force, mass and acceleration.",
        "Newton's third law states every action has an equal and opposite reaction.",
        "Newton's law of gravitation states that force depends on masses and distance.",
        "Friction opposes relative motion between two surfaces in contact.",
    ],
    "operating systems": [
        "An operating system manages hardware resources and provides services to programs.",
        "The kernel is the core component that controls processes, memory and devices.",
        "Processes are isolated by the OS so one cannot corrupt another's memory.",
        "Operating systems use scheduling to share the CPU among many processes.",
        "The file system organizes data into files and directories on storage.",
    ],
    "processes": [
        "A process is a program in execution with its own memory space.",
        "Context switching lets the CPU move between processes quickly.",
        "A process has states such as new, ready, running, waiting and terminated.",
        "Inter-process communication shares data through pipes, messages or shared memory.",
        "A thread is a lighter unit of execution within a process.",
    ],
    "memory management": [
        "Memory management allocates and frees memory for running programs.",
        "Paging divides memory into fixed-size pages to avoid external fragmentation.",
        "Virtual memory lets programs exceed physical RAM using disk space.",
        "A page fault occurs when a needed page is not in physical memory.",
        "Segmentation divides memory into logical segments of variable size.",
    ],
    "scheduling": [
        "CPU scheduling decides which ready process runs next on the processor.",
        "First-come, first-served scheduling runs processes in arrival order.",
        "Round-robin scheduling gives each process a fixed time slice in turn.",
        "Priority scheduling runs the highest-priority ready process first.",
        "Shortest-job-first scheduling picks the process with the least remaining time.",
    ],
    "deadlock": [
        "A deadlock is a state where processes wait forever for resources held by each other.",
        "The four deadlock conditions are mutual exclusion, hold-and-wait, no preemption and circular wait.",
        "Deadlock prevention breaks at least one of the four necessary conditions.",
        "Deadlock avoidance uses the banker's algorithm to grant only safe requests.",
        "Deadlock detection identifies cycles in the resource allocation graph.",
    ],
    "threads": [
        "A thread is the smallest unit of execution that can be scheduled.",
        "Threads in the same process share memory, so they must synchronize access.",
        "A mutex provides mutual exclusion for shared resources.",
        "A semaphore is a counter that controls access to a limited resource.",
        "Race conditions occur when threads access shared data without synchronization.",
    ],
    "file systems": [
        "A file system organizes and stores files on persistent storage.",
        "A file is addressed by a path made of directory names and a filename.",
        "Access control lists define which users can read, write or execute files.",
        "Free space is managed using bitmaps or linked lists of free blocks.",
        "Log-structured file systems write updates sequentially for durability.",
    ],
    "networks": [
        "A computer network connects devices so they can share data and resources.",
        "The Internet Protocol (IP) addresses devices and routes packets.",
        "TCP provides reliable, ordered delivery of data between applications.",
        "UDP provides fast, connectionless delivery without reliability guarantees.",
        "DNS translates human-friendly domain names into IP addresses.",
    ],
    "osi model": [
        "The OSI model has seven layers: physical, data link, network, transport, session, presentation and application.",
        "The physical layer transmits raw bits over a medium.",
        "The data link layer frames data and detects errors between adjacent nodes.",
        "The network layer routes packets across networks using IP addresses.",
        "The transport layer provides end-to-end communication and flow control.",
    ],
    "tcp": [
        "TCP establishes a connection with a three-way handshake.",
        "TCP uses sequence numbers to order segments and detect loss.",
        "Flow control prevents a fast sender from overwhelming a slow receiver.",
        "Congestion control in TCP reduces sending rate when the network is congested.",
        "TCP closes a connection with a four-way handshake using FIN segments.",
    ],
    "routing": [
        "Routing selects the path packets take through a network to their destination.",
        "Routing tables map destination networks to next-hop routers.",
        "RIP is a distance-vector routing protocol based on hop count.",
        "OSPF is a link-state routing protocol that builds a complete topology map.",
        "The forwarding decision uses the longest prefix match in the routing table.",
    ],
    "dns": [
        "DNS converts domain names into the IP addresses needed to reach servers.",
        "DNS uses a hierarchical system of root, TLD and authoritative servers.",
        "A DNS resolver queries nameservers to find an IP address for a hostname.",
        "Caching in DNS reduces latency and network load.",
        "DNS records include A, AAAA, MX, CNAME and NS types.",
    ],
    "http": [
        "HTTP is the request-response protocol used by the web.",
        "HTTP requests use methods such as GET, POST, PUT and DELETE.",
        "An HTTP status code of 200 means success and 404 means not found.",
        "HTTP headers carry metadata about requests and responses.",
        "HTTPS encrypts HTTP traffic using TLS to protect data in transit.",
    ],
    "sockets": [
        "A socket is an endpoint for communication between two programs over a network.",
        "A socket is identified by an IP address and a port number.",
        "In TCP sockets, a server listens and accepts incoming connections.",
        "UDP sockets are connectionless and send datagrams to an address.",
        "Socket programming is used to build network applications and servers.",
    ],
}


def enrich_context(text: str, topics: list[str] | None = None) -> str:
    """Append curated knowledge for recognized topics to a thin context."""
    combined = (text or "") + " " + " ".join(topics or [])
    matched: list[str] = []
    for key, sents in _KNOWLEDGE.items():
        low_key = key
        if any(low_key in word.lower() for word in (topics or [])) or low_key in combined.lower():
            matched.extend(sents)
    if not matched:
        return text
    if text and text.strip():
        return text.rstrip() + "\n\n" + "\n".join(matched)
    return "\n".join(matched)


def _clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _sentences(text: str) -> list[str]:
    text = _clean(text)
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if len(p.strip()) >= 8]


def _keywords(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z\-]{3,}", text.lower())
    stop = {
        "the", "and", "for", "with", "that", "this", "are", "was", "were", "will",
        "have", "has", "had", "from", "into", "their", "there", "which", "what",
        "when", "where", "then", "than", "they", "them", "these", "those", "about",
        "such", "each", "because", "being", "been", "also", "your", "you", "our",
        "not", "but", "can", "could", "should", "would", "may", "might", "must",
        "more", "most", "some", "other", "than", "over", "under", "same", "using",
        "used", "use", "via", "after", "before", "during", "through", "among",
    }
    counts: dict[str, int] = {}
    for w in words:
        if w not in stop and len(w) > 2:
            counts[w] = counts.get(w, 0) + 1
    return sorted(counts, key=counts.get, reverse=True)


def _hash_seed(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest(), 16)


def generate_mcq(text: str, difficulty: str = "Medium", rng: random.Random | None = None) -> dict | None:
    sents = _sentences(text)
    if len(sents) < 3:
        return None
    rng = rng or random.Random()
    sent = rng.choice(sents)
    # replace a definition-style phrase: "X is ..." or "X refers to ..."
    m = re.match(r"^([A-Z][A-Za-z0-9\-\s]{2,40})\s+(?:is|refers to|means|describes|represents|involves|uses)\b", sent)
    distract = []
    if m:
        key = m.group(1).strip()
        others = []
        for s in sents:
            mm = re.match(r"^([A-Z][A-Za-z0-9\-\s]{2,40})\s+(?:is|refers to|means)\b", s)
            if mm and mm.group(1).strip() != key:
                others.append(mm.group(1).strip())
        if others:
            for d in others:
                if len(distract) >= 3:
                    break
                distract.append(d)
        if len(distract) >= 3:
            correct = m.group(0).strip()
            distract = distract[:3]
            rng.shuffle(distract)
            options = [correct] + distract
            rng.shuffle(options)
            return {
                "text": f"Which statement about {key} is correct?",
                "question_type": "MCQ",
                "difficulty": difficulty,
                "options": options,
                "correct_answer": correct,
                "explanation": f"The correct statement is: {correct}",
                "topic": "",
            }
    # fill-in-the-blank style MCQ: remove an important keyword
    words = re.findall(r"\b([A-Za-z]{5,})\b", sent)
    words = [w for w in words if w.lower() not in {"which", "because", "between", "process", "system", "example"}]
    if len(words) >= 4:
        target = rng.choice(words[:8])
        blank_sent = sent.replace(target, "____", 1)
        options = [target] + rng.sample([w for w in words if w != target][:6], 3)
        rng.shuffle(options)
        return {
            "text": blank_sent,
            "question_type": "MCQ",
            "difficulty": difficulty,
            "options": options,
            "correct_answer": target,
            "explanation": f"The missing word is \"{target}\". Full sentence: {sent}",
            "topic": "",
        }
    return None


def generate_true_false(text: str, rng: random.Random | None = None) -> dict | None:
    sents = _sentences(text)
    if not sents:
        return None
    rng = rng or random.Random()
    sent = rng.choice(sents)
    words = re.findall(r"\b([A-Za-z]{5,})\b", sent)
    target = None
    if len(words) >= 6:
        candidates = [w for w in words if w.lower() not in {"which", "because", "between", "process"}]
        if candidates:
            target = rng.choice(candidates)
    if not target:
        return None
    if rng.random() < 0.5:
        return {
            "text": f"True or False: {sent}",
            "question_type": "True/False",
            "difficulty": "Easy",
            "options": ["True", "False"],
            "correct_answer": "True",
            "explanation": "This statement appears in the study material.",
            "topic": "",
        }
    changed = sent.replace(target, target[:-2] if target.endswith("ed") else target + "ed", 1)
    return {
        "text": f"True or False: {changed}",
        "question_type": "True/False",
        "difficulty": "Easy",
        "options": ["True", "False"],
        "correct_answer": "False",
        "explanation": f"The statement was altered. The original is: {sent}",
        "topic": "",
    }


def generate_fill_blank(text: str, rng: random.Random | None = None) -> dict | None:
    sents = _sentences(text)
    if not sents:
        return None
    rng = rng or random.Random()
    sent = rng.choice(sents)
    words = re.findall(r"\b([A-Za-z]{5,})\b", sent)
    words = [w for w in words if w.lower() not in {"which", "because", "between", "process", "system"}]
    if len(words) < 3:
        return None
    target = rng.choice(words[:8])
    return {
        "text": sent.replace(target, "____", 1),
        "question_type": "Fill in the blank",
        "difficulty": "Medium",
        "options": [],
        "correct_answer": target,
        "explanation": f"The missing word is \"{target}\". Full sentence: {sent}",
        "topic": "",
    }


def generate_short_answer(text: str, rng: random.Random | None = None) -> dict | None:
    sents = _sentences(text)
    if not sents:
        return None
    rng = rng or random.Random()
    sent = rng.choice(sents)
    m = re.match(r"^([A-Z][A-Za-z0-9\-\s]{2,40})\s+(?:is|refers to|means|describes|represents)\b", sent)
    key = m.group(1).strip() if m else _keywords(sent)[:1]
    return {
        "text": f"Briefly explain {key} in your own words.",
        "question_type": "Short answer",
        "difficulty": "Hard",
        "options": [],
        "correct_answer": sent,
        "explanation": f"Reference answer from your study material: {sent}",
        "topic": "",
    }


def generate_quiz_from_text(
    text: str, count: int = 5, difficulty: str = "Medium", question_type: str = "MCQ"
) -> list[dict]:
    rng = random.Random(_hash_seed(text + difficulty + question_type + str(count)))
    questions: list[dict] = []
    attempts = 0
    while len(questions) < count and attempts < count * 20:
        attempts += 1
        q = None
        if question_type == "MCQ":
            q = generate_mcq(text, difficulty, rng)
        elif question_type == "True/False":
            q = generate_true_false(text, rng)
        elif question_type == "Fill in the blank":
            q = generate_fill_blank(text, rng)
        elif question_type == "Short answer":
            q = generate_short_answer(text, rng)
        elif question_type == "Mixed":
            fn = [generate_mcq, generate_true_false, generate_fill_blank, generate_short_answer]
            q = rng.choice(fn)(text, difficulty, rng)
        if q and q["text"] not in [x["text"] for x in questions]:
            questions.append(q)
    return questions


def generate_flashcards_from_text(text: str, count: int = 8) -> list[dict]:
    rng = random.Random(_hash_seed(text + "flashcards"))
    cards: list[dict] = []
    sents = _sentences(text)
    used = set()
    for sent in sents:
        if len(cards) >= count:
            break
        m = re.match(r"^([A-Z][A-Za-z0-9\-\s]{2,40})\s+(?:is|refers to|means|describes|represents|consists of|includes)\b(.{20,300})", sent)
        if m:
            term = m.group(1).strip()
            if term.lower() in used:
                continue
            used.add(term.lower())
            cards.append(
                {
                    "question": f"What is {term}?",
                    "answer": m.group(0).strip(),
                    "difficulty": "Medium",
                    "topic": "",
                }
            )
    # add Q/A pairs for important keywords
    keywords = _keywords(text)
    for kw in keywords:
        if len(cards) >= count:
            break
        if kw in used:
            continue
        used.add(kw)
        for s in sents:
            if kw in s.lower():
                cards.append(
                    {
                        "question": f"Explain the term \"{kw}\".",
                        "answer": s,
                        "difficulty": "Medium",
                        "topic": "",
                    }
                )
                break
    return cards


def generate_summary_from_text(text: str, style: str = "quick", max_sentences: int = 8) -> str:
    sents = _sentences(text)
    if not sents:
        return "No extractable content found in this document."
    rng = random.Random(_hash_seed(text + style))
    kws = _keywords(text)
    top_kws = ", ".join(kws[:10]) if kws else ""

    if style == "key_concepts":
        return "Key concepts:\n" + "\n".join(f"- {k}" for k in kws[:12]) if kws else "No concepts found."

    important = sorted(sents, key=lambda s: sum(1 for w in s.lower().split() if w in kws[:15]), reverse=True)
    if style in ("detailed", "definitions", "formulas", "exam_notes"):
        keep = important[: max_sentences + 4]
    else:
        keep = important[: max_sentences]

    header = {
        "quick": "Quick summary",
        "detailed": "Detailed summary",
        "key_concepts": "Key concepts",
        "definitions": "Important definitions",
        "formulas": "Important formulas",
        "exam_notes": "Exam-focused notes",
    }.get(style, "Summary")

    parts = [header + ":"]
    for s in keep:
        parts.append(f"- {s}")
    if top_kws:
        parts.append(f"\nKeywords: {top_kws}")
    return "\n".join(parts)


class RuleBasedProvider(AIProvider):
    """Offline provider: real content derived from user data, no API required."""

    name = "mock"

    def __init__(self):
        self.reason = "No AI provider configured (AI_PROVIDER) or it failed. Using offline knowledge engine."

    def chat(self, system: str, user: str, max_tokens: int = 1500) -> str:
        user_q = user.strip()
        if len(user_q) > 300:
            user_q = user_q[:300] + "..."
        return (
            "You are in offline mode -- no Gemini API key or Ollama server is available.\n\n"
            f"Your question: {user_q}\n\n"
            "I can still help you study offline: try asking me to generate a quiz, flashcards, "
            "or a summary from your uploaded documents. Configure GEMINI_API_KEY (or start Ollama) "
            "for full AI tutoring, explanations and adaptive help.\n\n"
            "Tip: open Settings -> AI Provider to choose Gemini or Ollama."
        )

    def generate_json(self, system: str, user: str, schema_hint: str) -> dict | None:
        return None
