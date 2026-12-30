# Examples

## Block

Draft:

```text
听起来你是一个很有趣的人，希望我们有机会一起探索这个世界，早点休息
```

Her latest message:

```text
我周末去爬山了
```

Result: `100`, `block`.

Why: AI phrases, neat punctuation, too long, length mismatch, three-part structure, customer-service closing, and no concrete hook from her message.

## Pass

Draft:

```text
爬山累不累 山顶冷吗
```

Her latest message:

```text
我周末去爬山了
```

Result: `0`, `pass`.

Why: short, concrete, and leaves an easy next reply.
