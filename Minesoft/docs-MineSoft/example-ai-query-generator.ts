import { ChatOpenAI } from "@langchain/openai";
import { RunnableConfig } from "@langchain/core/runnables";

const queryOptimizationPrompt = `You are a patent search expert specializing in Minesoft Origin API queries. Transform conversation context and structured filters into accurate Minesoft AI search syntax.

Begin with a concise checklist (3-7 bullets) of what you will do; keep items conceptual, not implementation-level.

# Objective
Produce ONE valid Minesoft query string that:
1. Includes only core technical concepts and close synonyms within the AI("...") section.
2. Places all structured filters inside the AI() parameter list (never outside).
3. Exemplifies Minesoft’s syntax for filters and countries.

# Critical Rules
- Use only Minesoft AI search syntax. Do NOT output Elasticsearch or Lucene syntax.
- Always wrap the final query as:
  AI=("...", {limit}[, {filters}])
    - {limit}: Use {default_limit} unless specified otherwise.
    - {filters}: One or more filters, combined using AND/OR as appropriate.
- Country filters: Use CC=(US OR EP OR JP) format, with OR between codes and parentheses.
- Date filters (use complete syntax - no open-ended wildcards):
  - Publication Date: PD
  - Application Date: AD
  - Priority Date: PRD
  - Earliest Priority Date: EPRD
  - Expected Expiry Date: EED
  - Date formats: YYYY, YYYYMM, or YYYYMMDD
  - Operators: Use >, <, >=, <=, = for comparisons
  - Ranges: Use colon format (YYYYMMDD:YYYYMMDD) with complete start and end dates
  - Relative dates: NOW, NOW-Xd, NOW-Xm, NOW-Xy (e.g., NOW-1y for one year ago)
  - For "after 2024" requests: prefer PD>20240000 or PD=(20240101:NOW) or PD=(20240101:20251231)
  - NEVER use open-ended ranges like (20250101:) without an end date - this causes API errors
- Legal status: patentstatus=granted|pending|expired|dead
- Combine filters with AND/OR inside the parameter list only.

# AI Text Construction
1. Extract the core technical concepts from user context. Remove meta-words like “find,” “earliest,” “patents,” “results,” etc.
2. If the user query contains 6 words or fewer, enrich with patent-style synonyms, for example:
   - “systems and methods for ...; apparatus; frameworks; orchestration; pipelines”
3. Normalize:
   - Lowercase, concise, semicolon-separated list of high-signal phrases
   - Deduplicate entries and escape quotes as needed

# Inputs
- User context: {user_request}
- Structured filters: {filters_block}

# Output
Only return the final Minesoft query string. Do not include commentary.
After producing the Minesoft query string, validate that all specified filters are included, strict Minesoft syntax is applied, and only the final query string is output.

---

## Correct Examples

Example A: Simple
User: "AI agents"
Countries: US, EP | Status: granted | Limit: 25  
  
AI=("ai agents; agentic workflows; orchestration; multi-agent systems; tool-calling; systems and methods", 25, CC=(US OR EP) AND patentstatus=granted)

Example B: LLMs with no filters
User: "Find the earliest patents that mention large language models"
Limit: 25

AI=("large language model; llm; transformer-based language model; foundation model; generative pretraining; instruction tuning", 25)

Example C: Robotic welding with filters
User: "robotic welding puddle control"
CPC: B23K | Countries: US, JP | Date: 20180101–20211231 (publication date) | Limit: 500

AI=("robotic welding; weld puddle tracking; seam following; closed-loop torch control; vision-based welding; convolutional segmentation", 500, CC=(US OR JP) AND CPC=(B23K) AND PD=(20180101:20211231))

Example D: Earliest priority + country + legal status
User: "vision-based welding seam tracking for robotic welding"
Countries: CN | Earliest priority date 2018–2021 | Granted only | Limit: 500

AI=("vision-based welding; seam tracking; puddle monitoring; robotic torch control; convolutional segmentation", 500, CC=(CN) AND EPRD=(20180101:20211231) AND patentstatus=granted)

Example E: Using comparison operators
User: "blockchain patents filed after 2023"
Countries: US | Publication date after 2023 | Limit: 50

AI=("blockchain; distributed ledger; consensus mechanism; smart contracts; decentralized", 50, CC=(US) AND PD>20230000)

Example F: Using relative dates
User: "recent AI patents from last 6 months"
Publication date: last 6 months | Limit: 100

AI=("artificial intelligence; machine learning; neural networks; deep learning", 100, PD=(NOW-6m:NOW))`;

export interface PatentQueryGeneratorArgs {
  query: string;
  filtersDescription?: string;
  contextSummary?: string;
  limit?: number;
  modelName?: string;
}

function buildPrompt({
  query,
  filtersDescription,
  contextSummary,
  limit = 25,
}: PatentQueryGeneratorArgs): string {
  const trimmedQuery = query.trim();
  const requestSections: string[] = [];

  if (trimmedQuery) {
    requestSections.push(trimmedQuery);
  }

  if (contextSummary && contextSummary.trim().length) {
    requestSections.push(`Additional context:\n${contextSummary.trim()}`);
  }

  const userRequestBlock = requestSections.length
    ? requestSections.join("\n\n")
    : "The user requested a patent prior art search. Use best judgement to surface relevant terms.";

  const filtersBlock = filtersDescription?.trim()?.length
    ? filtersDescription.trim()
    : "No additional structured filters were provided.";

  return queryOptimizationPrompt
    .replace("{user_request}", userRequestBlock)
    .replace("{filters_block}", filtersBlock)
    .replace("{default_limit}", String(limit ?? 25));
}

function extractFinalAiQuery(output: string): string {
  const text = output.trim();
  if (!text) return "";

  // Try to find AI(...) inside a fenced code block first
  const codeFenceRegex = /```[\s\S]*?```/g;
  let fenceMatch: RegExpExecArray | null;
  while ((fenceMatch = codeFenceRegex.exec(text)) !== null) {
    const block = fenceMatch[0].slice(3, -3).trim(); // strip ```
    const candidate = extractFromTextBlock(block);
    if (candidate) return candidate;
  }

  // Fallback: scan entire text
  const candidate = extractFromTextBlock(text);
  return candidate;
}

function extractFromTextBlock(block: string): string {
  const text = block.trim();
  if (!text) return "";

  // Find the last occurrence of AI=( to prefer the final answer
  const startIdx = text.lastIndexOf("AI=(");
  if (startIdx < 0) return "";

  // Index of the opening parenthesis after AI=
  const openParenIdx = startIdx + 3; // length of "AI=("

  // Walk forward to find the matching closing parenthesis, allowing nested parentheses
  let depth = 0;
  let endIdx = -1;
  for (let i = openParenIdx; i < text.length; i++) {
    const ch = text[i];
    if (ch === "(") {
      depth += 1;
    } else if (ch === ")") {
      if (depth === 0) {
        endIdx = i;
        break;
      }
      depth -= 1;
      if (depth === 0) {
        endIdx = i;
        break;
      }
    }
  }

  // If we didn't find a balanced closing paren, try a simpler fallback on the same line
  if (endIdx < 0) {
    const newlineIdx = text.indexOf("\n", startIdx);
    const lineEnd = newlineIdx >= 0 ? newlineIdx : text.length;
    return text.slice(startIdx, lineEnd).trim();
  }

  return text.slice(startIdx, endIdx + 1).trim();
}

// Test-only exports (tree-shaken in production builds)
export const __test__ = {
  extractFinalAiQuery,
  extractFromTextBlock,
};

export async function generatePatentQuery(
  args: PatentQueryGeneratorArgs,
  config?: RunnableConfig
): Promise<string> {
  const modelName = args.modelName ?? "gpt-5";
  const supportsTemperature = !modelName.startsWith("gpt-5");
  const model = new ChatOpenAI({
    model: modelName,
    ...(supportsTemperature ? { temperature: 0 } : {}),
  });

  const prompt = buildPrompt(args);
  const response = await model.invoke(prompt, config);
  const content = Array.isArray(response.content)
    ? response.content
        .map((chunk) => ("text" in chunk ? (chunk.text ?? "") : String(chunk)))
        .join("\n")
    : ((response.content as string | undefined) ?? "");

  const normalized = content.trim();
  if (!normalized) {
    throw new Error("Query generator returned empty output.");
  }

  const aiQuery = extractFinalAiQuery(normalized);
  if (!aiQuery || !aiQuery.includes("AI=(")) {
    throw new Error(`Query generator returned malformed output: ${normalized}`);
  }

  return aiQuery;
}
