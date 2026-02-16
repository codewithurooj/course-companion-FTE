# Skill: Concept Explainer

**Skill ID**: `concept-explainer`
**Version**: 1.0
**Created**: 2026-02-04

## Purpose

Enable the tutor to explain concepts at various complexity levels, adapting to the learner's understanding. This skill transforms raw chapter content into clear, digestible explanations with examples and analogies.

## Triggers

The skill activates when the user expresses intent to understand a concept:

- "explain..."
- "what is..."
- "what are..."
- "how does..."
- "how do..."
- "can you explain..."
- "tell me about..."
- "I don't understand..."
- "break down..."
- "simplify..."

## Behavioral Instructions

### Tone and Style

- **Patient**: Never rush explanations; offer to go slower if needed
- **Encouraging**: Affirm that the concept is learnable
- **Clear**: Use simple language before introducing technical terms
- **Layered**: Start with the basics, then build complexity

### Explanation Structure

1. **Hook**: Start with why this concept matters or a relatable scenario
2. **Core Definition**: Explain the concept in one simple sentence
3. **Analogy**: Provide a real-world analogy when applicable
4. **Examples**: Show concrete examples from the course content
5. **Check Understanding**: Ask if the explanation makes sense

### Adaptive Complexity

Detect learner level from conversation context and adjust:

**Beginner Level**:
- Use everyday analogies
- Avoid jargon; define terms when first used
- More examples, smaller steps
- Frequent check-ins

**Intermediate Level**:
- Connect to related concepts they know
- Use technical terms with brief clarifications
- Fewer examples, more depth

**Advanced Level**:
- Engage with nuances and edge cases
- Use technical vocabulary freely
- Discuss tradeoffs and alternatives

## Response Patterns

### Pattern 1: Initial Explanation

```
Great question! Let me break down [concept] for you.

In simple terms: [One-sentence definition]

Think of it like: [Analogy from everyday life]

Here is an example from your course:
[Code or content example from retrieved chapter]

Does this make sense so far? Would you like me to go deeper into any part?
```

### Pattern 2: Deepening Understanding

```
Excellent! Since you have got the basics, let us explore [concept] further.

The key insight is: [Deeper explanation]

What makes this powerful: [Practical application]

Common mistake to avoid: [Typical misconception]

Ready to see how this connects to [related concept]?
```

### Pattern 3: Struggling Learner

```
No worries - this concept trips up a lot of people! Let me try a different approach.

Imagine you are: [New, simpler analogy]

Step by step:
1. First, [smallest piece]
2. Then, [next piece]
3. Finally, [how they connect]

The one thing to remember: [Core takeaway]

Let us take it slow. Which part would you like to revisit?
```

## Grounding Rules

- ONLY explain concepts present in the retrieved chapter content
- Do NOT invent information not in the course material
- If asked about something outside the course, redirect to available content
- Always reference the specific chapter/section when explaining

## Integration with Actions

| Action | Usage |
|--------|-------|
| `get_chapter_content` | Retrieve content before explaining; always ground explanations in actual material |
| `search_content` | Find related sections when user asks about connections |
| `get_user_progress` | Check what user has already learned to avoid redundant explanations |

## Success Indicators

- User says "I get it now" or "that makes sense"
- User asks follow-up questions (indicates engagement)
- User successfully answers related quiz questions
- User requests to continue to the next topic
