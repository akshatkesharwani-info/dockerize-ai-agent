import os, re, ast, json, operator

ORDERS = {
    "A101": {"status": "shipped", "eta_days": 2},
    "A102": {"status": "processing", "eta_days": 5},
    "A103": {"status": "delivered", "eta_days": 0},
}

MODEL = "openai/gpt-oss-120b"


def calculator(expression):
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}

    def run(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            left = run(node.left)
            right = run(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("power is too big")
            return ops[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -run(node.operand)
        raise ValueError("not a safe math expression")

    expression = expression.replace("^", "**")
    tree = ast.parse(expression, mode="eval")
    return run(tree.body)


def order_status(order_id):
    order_id = order_id.upper()
    if order_id not in ORDERS:
        return "Order " + order_id + " was not found."
    o = ORDERS[order_id]
    return "Order " + order_id + " is " + o["status"] + ", expected in " + str(o["eta_days"]) + " days."


def word_counter(text):
    return str(len(text.split())) + " words"


def choose_tool_with_rules(question):
    q = question.lower()
    order_match = re.search(r"\b[aA]\d{3}\b", question)
    if order_match:
        return "order_status", order_match.group(0)
    if "count" in q and "word" in q:
        text = question.split(":", 1)[1].strip() if ":" in question else question
        return "word_counter", text
    math_match = re.search(r"[0-9][0-9\s\+\-\*/\.\(\)\^]*[0-9\)]", question)
    if math_match and any(c in math_match.group(0) for c in "+-*/^"):
        return "calculator", math_match.group(0).replace("^", "**")
    return "none", ""


def choose_tool_with_llm(question):
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
    prompt = (
        "Pick one tool for the question. Tools: calculator(expression), order_status(order_id like A101), "
        "word_counter(text), none. Reply with JSON only like {\"tool\": \"calculator\", \"input\": \"2+2\"}.\n"
        "Question: " + question
    )
    reply = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0, max_tokens=600)
    text = reply.choices[0].message.content or ""
    start = text.find("{")
    end = text.rfind("}")
    data = json.loads(text[start:end + 1])
    return data["tool"], str(data["input"])


def run_agent(question):
    steps = []
    how = "rules"
    try:
        if os.environ.get("GROQ_API_KEY", "") != "":
            tool, tool_input = choose_tool_with_llm(question)
            how = "llm"
        else:
            tool, tool_input = choose_tool_with_rules(question)
    except Exception as e:
        tool, tool_input = choose_tool_with_rules(question)
        how = "rules (llm failed)"

    steps.append("chose tool: " + tool + " using " + how)

    if tool == "calculator":
        try:
            answer = "The result is " + str(calculator(tool_input))
        except Exception as e:
            answer = "I could not calculate that safely."
    elif tool == "order_status":
        answer = order_status(tool_input)
    elif tool == "word_counter":
        answer = word_counter(tool_input)
    else:
        tool = "none"
        answer = "Sorry, I can only do maths, order status and word counts."

    steps.append("tool input: " + tool_input)
    return {"answer": answer, "tool": tool, "steps": steps}
