export interface PatentDocument {
  // Core identification
  id: string;
  title: string;
  abstract: string;
  fullText?: string; // For RAG pipeline
  publicationNumber: string;
  score?: number;

  // Patent content
  claims?: string[];
  description?: string;
  descriptions?: string[];
  citations?: string[];

  // Bibliographic metadata
  assignee?: string; // Primary assignee name
  assignees?: string[]; // All assignees
  inventors?: string[]; // Inventor names
  publicationDate?: string; // Formatted date YYYY-MM-DD
  applicationDate?: string; // Filing date
  kindCode?: string; // Patent type (B1, B2, A1)
  entityStatus?: string; // SMALL, LARGE entity
  technologyFields?: string[]; // IPC technology classifications
  claimsCount?: number; // Total claims
  independentClaimsCount?: number;
  patentFamily?: string; // Family ID for related patents
  priorities?: Array<{
    // Priority claims
    number: string;
    date: string;
  }>;
}

export interface PatentSearchResult {
  patents: PatentDocument[];
  totalResults: number;
  searchQuery: string;
  searchTime: number;
}

export interface PatentSearchFilters {
  country?: string[]; // Only applied when user specifies
  date_range?: {
    from: string; // YYYY-MM-DD
    to: string; // YYYY-MM-DD
  };
  assignee?: string;
  maxResults?: number;
}

export interface PatentSearchParams {
  query: string;
  filters?: PatentSearchFilters;
  offset?: number;
}

interface MinesoftSearchResponse {
  numFound: number;
  start: number;
  maxScore: number;
  numFoundExact: boolean;
  docs: Array<{
    id: string;
    score: number;
  }>;
}

interface MinesoftPublicationResponse {
  // Content fields
  titles?: string[];
  abstracts?: string[];
  description?: string;
  descriptions?: string[];
  firstclaims?: string[];
  claims?: string[];
  citations?: string[];

  // Bibliographic fields
  publicationnumber?: string;
  publicationdate?: number | string;
  applicationdate?: number | string;
  applicationnumber?: string;
  kindcode?: string;
  entitystatus?: string;
  claimscount?: number;
  independentclaimscount?: number;
  docdbfamilyid?: string;
  ipctechnologyfield?: string[];
  ipctechnologysector?: string[];

  // Entity information
  assignees?: Array<{
    name: string;
    address?: {
      city?: string;
      state?: string;
      country?: string;
    };
  }>;
  inventors?: Array<{
    name: string;
    address?: {
      city?: string;
      state?: string;
      country?: string;
    };
  }>;
  priorities?: Array<{
    value: string;
    date: string;
  }>;
}

// In-memory cache with TTL
class Cache<T> {
  private cache = new Map<string, { data: T; expires: number }>();
  private ttl: number;

  constructor(ttlMinutes: number = 30) {
    this.ttl = ttlMinutes * 60 * 1000; // Convert to milliseconds
  }

  set(key: string, value: T): void {
    const expires = Date.now() + this.ttl;
    this.cache.set(key, { data: value, expires });
  }

  get(key: string): T | null {
    const entry = this.cache.get(key);
    if (!entry) return null;

    if (Date.now() > entry.expires) {
      this.cache.delete(key);
      return null;
    }

    return entry.data;
  }

  clear(): void {
    this.cache.clear();
  }
}

export class MinesoftAPIClient {
  private apiKey: string;
  private queryUrl: string;
  private publicationUrl: string;
  private bulkPublicationUrl: string;
  private searchCache: Cache<PatentSearchResult>;
  private fullTextCache: Cache<PatentDocument>;

  /**
   * Strips HTML tags and cleans up text content from patent data
   * Handles common HTML entities and nested tags found in patent documents
   */
  private stripHtml(html: string | undefined): string {
    if (!html) return "";

    // Remove all HTML tags and their attributes
    let text = html.replace(/<[^>]*>/g, "");

    // Decode common HTML entities
    text = text
      .replace(/&amp;/g, "&")
      .replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">")
      .replace(/&quot;/g, '"')
      .replace(/&#39;/g, "'")
      .replace(/&nbsp;/g, " ")
      .replace(/&#(\d+);/g, (_match, dec) => String.fromCharCode(dec))
      .replace(/&#x([a-fA-F0-9]+);/g, (_match, hex) =>
        String.fromCharCode(parseInt(hex, 16))
      );

    // Clean up excessive whitespace
    text = text
      .replace(/\s+/g, " ") // Replace multiple spaces with single space
      .replace(/\n\s*\n/g, "\n") // Remove empty lines
      .trim();

    return text;
  }

  /**
   * Strips HTML from an array of strings (e.g., claims array)
   */
  private stripHtmlArray(items: string[] | undefined): string[] {
    if (!items) return [];
    return items.map((item) => this.stripHtml(item));
  }

  constructor() {
    this.apiKey = process.env.MINESOFT_API_KEY || "";
    this.queryUrl =
      process.env.MINESOFT_QUERY_URL ||
      "https://origin-api.minesoft.com/v1/query/";
    this.publicationUrl =
      process.env.MINESOFT_PUBLICATION_URL ||
      "https://origin-api.minesoft.com/v1/publication/";
    this.bulkPublicationUrl =
      process.env.MINESOFT_BULK_PUBLICATION_URL ||
      "https://origin-api.minesoft.com/v1/bulkpublications/";

    this.searchCache = new Cache<PatentSearchResult>(30); // 30 minutes
    this.fullTextCache = new Cache<PatentDocument>(30); // 30 minutes

    if (!this.apiKey) {
      throw new Error("MINESOFT_API_KEY environment variable is required");
    }

    // Note: bulkPublicationUrl is reserved for future batch operations
    console.debug(
      "Minesoft API client initialized with bulk URL:",
      this.bulkPublicationUrl
    );
  }

  private async makeRequest(
    url: string,
    options: RequestInit
  ): Promise<Response> {
    const headers = {
      Authorization: `Bearer ${this.apiKey}`,
      "Content-Type": "application/x-www-form-urlencoded",
      ...options.headers,
    };

    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      if (response.status === 429) {
        throw new Error("Rate limit exceeded. Please try again later.");
      } else if (response.status >= 500) {
        throw new Error(
          "Minesoft API is temporarily unavailable. Please try again later."
        );
      } else if (response.status === 401) {
        throw new Error("Invalid Minesoft API credentials.");
      } else {
        const errorText = await response.text();
        throw new Error(
          `Minesoft API error: ${response.status} ${response.statusText} - ${errorText}`
        );
      }
    }

    return response;
  }

  private buildSearchQuery(params: PatentSearchParams): string {
    // The query should already be in proper Minesoft AI=() format from the query generator
    // We just pass it through as-is
    return params.query;
  }

  async searchPatentsWithFullText(
    params: PatentSearchParams
  ): Promise<PatentSearchResult> {
    const startTime = Date.now();
    const cacheKey = JSON.stringify(params);

    // Check cache first
    const cached = this.searchCache.get(cacheKey);
    if (cached) {
      return cached;
    }

    try {
      const query = this.buildSearchQuery(params);
      const maxResults = params.filters?.maxResults || 25;

      // Create form data for the Minesoft Origin API
      const formData = new URLSearchParams({
        query: query, // AI=("search terms", max_results)
        start: "0", // Starting index
        rows: maxResults.toString(), // Number of results
        sort: "score", // Sort by relevance score
        group: "publication", // Group by publication
        fl: "pn", // Fields to return (pn = publication number)
      });

      console.log("Minesoft API request:", {
        url: this.queryUrl,
        query: query,
        formData: formData.toString(),
      });

      const response = await this.makeRequest(this.queryUrl, {
        method: "POST",
        body: formData.toString(),
      });

      const data: MinesoftSearchResponse = await response.json();

      console.log("Minesoft API response:", data);

      if (!data.docs) {
        throw new Error("Invalid response format from Minesoft API");
      }

      // Create initial patent documents with IDs and scores
      const patents: PatentDocument[] = data.docs.map((doc) => ({
        id: doc.id,
        title: "", // Will be filled by publication details
        abstract: "", // Will be filled by publication details
        publicationNumber: doc.id,
        score: doc.score,
        // Other fields will be populated from publication API
      }));

      // Get full text for each patent using the publication API
      const patentsWithFullText = await this.bulkGetPatentsWithFullText(
        patents.map((p) => p.id)
      );

      // Merge full text data
      const enrichedPatents = patents.map((patent) => ({
        ...patent,
        ...patentsWithFullText[patent.id],
        // Ensure we keep the original score from search results
        score: patent.score,
      }));

      const result: PatentSearchResult = {
        patents: enrichedPatents,
        totalResults: data.numFound,
        searchQuery: params.query,
        searchTime: Date.now() - startTime,
      };

      console.log(`[MINESOFT] Final search result:`, {
        patentsCount: result.patents.length,
        totalResults: result.totalResults,
        firstPatent: result.patents[0]
          ? {
              id: result.patents[0].id,
              title: result.patents[0].title?.substring(0, 50),
              assignee: result.patents[0].assignee,
              publicationNumber: result.patents[0].publicationNumber,
            }
          : null,
      });

      // Cache the result
      this.searchCache.set(cacheKey, result);

      return result;
    } catch (error) {
      console.error("Patent search error:", error);
      if (error instanceof Error) {
        throw error;
      } else {
        throw new Error("Unknown error occurred during patent search");
      }
    }
  }

  async bulkGetPatentsWithFullText(
    patentIds: string[]
  ): Promise<Record<string, PatentDocument>> {
    const results: Record<string, PatentDocument> = {};
    const uncachedIds: string[] = [];

    // Check cache first
    for (const id of patentIds) {
      const cached = this.fullTextCache.get(id);
      if (cached) {
        results[id] = cached;
      } else {
        uncachedIds.push(id);
      }
    }

    if (uncachedIds.length === 0) {
      return results;
    }

    try {
      // Process in batches of 5
      const batchSize = 5;
      for (let i = 0; i < uncachedIds.length; i += batchSize) {
        const batch = uncachedIds.slice(i, i + batchSize);

        const batchPromises = batch.map(async (id) => {
          try {
            // Use POST request with form data like the working Python implementation
            const formData = new URLSearchParams({
              id: id,
            });

            console.log(`Fetching full text for patent ${id}:`, {
              url: this.publicationUrl,
              formData: formData.toString(),
            });

            const response = await this.makeRequest(this.publicationUrl, {
              method: "POST",
              body: formData.toString(),
            });

            // Check content type before parsing
            const contentType = response.headers.get("content-type") || "";
            if (!contentType.includes("application/json")) {
              throw new Error(
                `Expected JSON but got ${contentType} for patent ${id}`
              );
            }

            const data: MinesoftPublicationResponse = await response.json();

            console.log(
              `[MINESOFT] Patent ${id} raw data keys:`,
              Object.keys(data).slice(0, 10)
            );
            console.log(
              `[MINESOFT] Patent ${id} title:`,
              data.titles?.[0]?.substring(0, 50)
            );
            console.log(
              `[MINESOFT] Patent ${id} assignees:`,
              data.assignees?.[0]?.name
            );

            const fullText = this.extractFullText(data);
            const cleanedClaims =
              data.claims && data.claims.length
                ? this.stripHtmlArray(data.claims)
                : this.stripHtmlArray(data.firstclaims);
            const cleanedDescriptions =
              data.descriptions && data.descriptions.length
                ? this.stripHtmlArray(data.descriptions)
                : undefined;
            const descriptionContent =
              cleanedDescriptions && cleanedDescriptions.length
                ? cleanedDescriptions.join("\n\n")
                : this.stripHtml(data.description);

            const patent: PatentDocument = {
              // Core identification
              id,
              title: this.stripHtml(data.titles?.[0]) || "",
              abstract: this.stripHtml(data.abstracts?.[0]) || "",
              fullText,
              publicationNumber: data.publicationnumber || id,

              // Patent content
              claims: cleanedClaims,
              description: descriptionContent,
              descriptions: cleanedDescriptions,
              citations: data.citations || [],

              // Bibliographic metadata
              assignee: data.assignees?.[0]?.name,
              assignees: data.assignees?.map((a) => a.name),
              inventors: data.inventors?.map((i) => i.name),
              publicationDate: this.formatDate(data.publicationdate),
              applicationDate: this.formatDate(data.applicationdate),
              kindCode: data.kindcode,
              entityStatus: data.entitystatus,
              technologyFields: data.ipctechnologyfield,
              claimsCount: data.claimscount,
              independentClaimsCount: data.independentclaimscount,
              patentFamily: data.docdbfamilyid,
              priorities: data.priorities?.map((p) => ({
                number: p.value,
                date: p.date,
              })),
            };

            // Cache the result
            this.fullTextCache.set(id, patent);

            return { id, patent };
          } catch (error) {
            console.error(`Error fetching full text for patent ${id}:`, error);

            // Log additional context for debugging
            if (
              error instanceof Error &&
              error.message.includes("Expected JSON but got")
            ) {
              console.error(
                `Patent ${id}: API returned non-JSON response, possibly HTML login page`
              );
            }

            // Return empty patent data for failed requests
            const emptyPatent: PatentDocument = {
              id,
              title: "",
              abstract: "",
              publicationNumber: id,
              // Leave other fields undefined for failed requests
            };
            return { id, patent: emptyPatent };
          }
        });

        const batchResults = await Promise.all(batchPromises);

        for (const { id, patent } of batchResults) {
          results[id] = patent;
        }

        // Add delay between batches to avoid rate limiting
        if (i + batchSize < uncachedIds.length) {
          await new Promise((resolve) => setTimeout(resolve, 200));
        }
      }

      return results;
    } catch (error) {
      console.error("Error in bulk patent retrieval:", error);
      // Return partial results even if some failed
      return results;
    }
  }

  private formatDate(dateInt: number | string | undefined): string | undefined {
    if (!dateInt) return undefined;
    const dateStr = dateInt.toString();
    if (dateStr.length !== 8) return dateStr;

    const year = dateStr.substring(0, 4);
    const month = dateStr.substring(4, 6);
    const day = dateStr.substring(6, 8);
    return `${year}-${month}-${day}`;
  }

  private extractFullText(data: MinesoftPublicationResponse): string {
    const parts: string[] = [];

    // Include metadata header for context
    if (data.publicationnumber) {
      parts.push(`Patent Number: ${data.publicationnumber}`);
    }
    if (data.assignees?.[0]?.name) {
      parts.push(`Assignee: ${data.assignees[0].name}`);
    }
    if (data.inventors?.length) {
      parts.push(`Inventors: ${data.inventors.map((i) => i.name).join(", ")}`);
    }
    if (data.publicationdate) {
      parts.push(`Publication Date: ${this.formatDate(data.publicationdate)}`);
    }
    if (data.ipctechnologyfield?.length) {
      parts.push(`Technology Fields: ${data.ipctechnologyfield.join(", ")}`);
    }

    // Include content sections - strip HTML from all text content
    if (data.titles?.[0])
      parts.push(`\nTitle: ${this.stripHtml(data.titles[0])}`);
    if (data.abstracts?.[0])
      parts.push(`\nAbstract: ${this.stripHtml(data.abstracts[0])}`);
    if (data.description)
      parts.push(`\nDescription: ${this.stripHtml(data.description)}`);
    if (data.firstclaims?.[0]) {
      parts.push(`\nPrimary Claim: ${this.stripHtml(data.firstclaims[0])}`);
    }
    if (data.claimscount) {
      parts.push(
        `\nTotal Claims: ${data.claimscount} (${data.independentclaimscount || 0} independent)`
      );
    }

    return parts.join("\n");
  }

  // Helper method to clear caches (useful for testing)
  clearCaches(): void {
    this.searchCache.clear();
    this.fullTextCache.clear();
  }
}
