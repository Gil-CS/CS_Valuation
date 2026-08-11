import { GoogleGenAI } from "@google/genai";
import { CompanyAnalysis, Language, Source, ExtractedData } from "../types";

const ai = new GoogleGenAI({ apiKey: process.env.API_KEY });

const MODEL_ID = "gemini-3-pro-preview";

// Domains that are trusted to have stable, non-hallucinated deep links.
// All other domains will be converted to Search Queries to ensure the link works.
const SAFE_DOMAINS = [
  'wikipedia.org',
  'linkedin.com',
  // sec.gov is REMOVED because deep links to specific filings (EDGAR) often break or are hallucinated.
  'google.com',
  'finance.yahoo.com' // Yahoo Finance tickers are usually stable
];

const JSON_TEMPLATE = {
  company_name: "String",
  country_and_incorporation: ["Content string", [["Source Name", "URL"]]],
  number_of_employees: ["Content string", [["Source Name", "URL"]]],
  products_and_services: [
    {
      name: "Product Name",
      description: ["Content string", [["Source Name", "URL"]]],
      business_model: ["Content string", [["Source Name", "URL"]]],
      target_market: ["Content string", [["Source Name", "URL"]]],
      regulation: ["Content string", [["Source Name", "URL"]]],
      main_competitors: ["Content string", [["Source Name", "URL"]]],
      main_customers: ["Content string", [["Source Name", "URL"]]],
      main_brands: ["Content string", [["Source Name", "URL"]]],
      estimated_revenues: ["Content string", [["Source Name", "URL"]]],
      market_share: ["Content string", [["Source Name", "URL"]]]
    }
  ],
  transactions: [
    ["Transaction content", [["Source Name", "URL"]]]
  ],
  controversies: [
    ["Controversy content", [["Source Name", "URL"]]]
  ],
  company_description: "String with two paragraphs"
};

const SYSTEM_INSTRUCTION = `
You are a Valuation Research Assistant. 
Your goal is to provide accurate data with **100% FUNCTIONAL CITATIONS**.

**CRITICAL: THE "NO BROKEN LINKS" PROTOCOL**
The user requires that **every single link must work**.
To achieve this:

1.  **PREFER SEARCH URLS**:
    - Unless you have a Wikipedia or LinkedIn link, **use a Google Search URL** as your citation.
    - Example: Instead of "nytimes.com/2024/05/deal.html" (which might break), use "https://www.google.com/search?q=NYT+Deal+Announcement+May+2024".
    - **SEC FILINGS**: Do NOT provide direct links to SEC/EDGAR files (e.g., .htm, .txt). They break easily. ALWAYS use a search query for filings.

2.  **CONTENT MUST MATCH SOURCE**:
    - Before writing a fact, ensure the Source you cite actually contains that fact.
    - Do not cite a generic homepage for specific financial data.

3.  **STRICT JSON FORMAT**:
    - Return a SINGLE JSON object matching the template exactly.
    - Do not wrap in markdown if possible, but if you do, the parser will handle it.

TEMPLATE:
${JSON.stringify(JSON_TEMPLATE, null, 2)}
`;

/**
 * Helper to safely get a value from an object using multiple possible key variations.
 */
function getAnyKey(obj: any, keys: string[]) {
    if (!obj || typeof obj !== 'object') return undefined;
    for (const key of keys) {
        if (obj[key] !== undefined) return obj[key];
    }
    return undefined;
}

/**
 * Normalizes a Source entry with the "Link Safety Net".
 */
function normalizeSource(source: any): Source {
  if (!source) return ["Unknown Source", ""];

  let name = "Unknown Source";
  let url = "";

  if (Array.isArray(source)) {
    name = String(source[0] || "Unknown Source");
    url = String(source[1] || "");
  } else if (typeof source === 'object') {
    name = source.name || source.publisher || "Unknown Source";
    url = source.url || source.link || source.href || "";
  }

  // 1. Clean URL
  let safeUrl = url.trim();
  
  // 2. Handle Google Grounding/Vertex links -> Force Search
  if (safeUrl.includes('vertexaisearch') || safeUrl.includes('grounding-api')) {
    safeUrl = `https://www.google.com/search?q=${encodeURIComponent(name)}`;
  }

  // 3. LINK SAFETY NET:
  // If the URL is NOT from a Safe Domain whitelist, convert it to a Search Query.
  // This prevents 404s from hallucinated deep links to news sites or PDFs.
  let isSafeDomain = false;
  try {
    if (safeUrl.startsWith('http')) {
        const urlObj = new URL(safeUrl);
        isSafeDomain = SAFE_DOMAINS.some(d => urlObj.hostname.includes(d));
    }
  } catch (e) {
    isSafeDomain = false;
  }

  if (!isSafeDomain && safeUrl.startsWith('http')) {
     // CONVERT TO SEARCH QUERY
     safeUrl = `https://www.google.com/search?q=${encodeURIComponent(name)}`;
  }

  // 4. Adjust Name based on the Final URL
  try {
    if (safeUrl.startsWith('http')) {
      const urlObj = new URL(safeUrl);
      if (urlObj.hostname.includes('google.com') && urlObj.pathname.includes('/search')) {
        const query = urlObj.searchParams.get('q');
        if (query) {
          name = `Search: ${query}`;
        } else {
          name = 'Google Search';
        }
      } else {
        name = urlObj.hostname.replace(/^www\./, '');
      }
    }
  } catch (e) {
    // Ignore error
  }

  // 5. Final check
  if (!safeUrl.startsWith('http')) {
    safeUrl = ""; 
  }

  return [name, safeUrl];
}

/**
 * Normalizes ExtractedData.
 */
function normalizeExtractedData(data: any): ExtractedData {
  if (!data) return ["Data unavailable", []];

  // Case 1: Tuple
  if (Array.isArray(data)) {
    const rawContent = data[0];
    const content = typeof rawContent === 'string' 
      ? rawContent 
      : (rawContent?.content_string || rawContent?.content || JSON.stringify(rawContent));
    
    let sources: Source[] = [];
    if (Array.isArray(data[1])) {
       sources = data[1].map(normalizeSource).filter(s => s[1] !== "");
    }
    
    // If no valid source, we still show the content but maybe mark it? 
    // The requirement says "return matching message if unavailable".
    // But if we have content, we should show it.
    
    return [String(content), sources];
  }

  // Case 2: Object (Fallback if model outputs object instead of tuple)
  if (typeof data === 'object') {
    const content = data.content_string || data.content || data.description || "Data unavailable";
    const rawSources = data.list_of_sources || data.sources || data.citation || [];
    let sources = Array.isArray(rawSources) ? rawSources.map(normalizeSource).filter(s => s[1] !== "") : [];
    
    return [String(content), sources];
  }

  return [String(data), []];
}

/**
 * Walks the entire JSON tree and enforces the strict Typescript schema.
 */
function normalizeAnalysis(json: any): CompanyAnalysis {
    const rawProducts = getAnyKey(json, ['products_and_services', 'Products_and_services', 'productsAndServices', 'products', 'Products']) || [];

    return {
        company_name: String(getAnyKey(json, ['company_name', 'companyName']) || "Unknown Company"),
        company_description: String(getAnyKey(json, ['company_description', 'companyDescription']) || ""),
        
        country_and_incorporation: normalizeExtractedData(getAnyKey(json, ['country_and_incorporation', 'countryAndIncorporation'])),
        number_of_employees: normalizeExtractedData(getAnyKey(json, ['number_of_employees', 'numberOfEmployees', 'employees'])),
        
        transactions: Array.isArray(getAnyKey(json, ['transactions', 'Transactions'])) 
            ? getAnyKey(json, ['transactions', 'Transactions']).map(normalizeExtractedData) 
            : [],
            
        controversies: Array.isArray(getAnyKey(json, ['controversies', 'Controversies'])) 
            ? getAnyKey(json, ['controversies', 'Controversies']).map(normalizeExtractedData) 
            : [],
            
        products_and_services: Array.isArray(rawProducts)
            ? rawProducts.map((p: any) => ({
                name: String(getAnyKey(p, ['name', 'Name', 'product_name', 'service_name']) || "Unnamed Product"),
                description: normalizeExtractedData(getAnyKey(p, ['description', 'Description'])),
                business_model: normalizeExtractedData(getAnyKey(p, ['business_model', 'businessModel', 'Business Model'])),
                target_market: normalizeExtractedData(getAnyKey(p, ['target_market', 'targetMarket', 'Target Market'])),
                regulation: normalizeExtractedData(getAnyKey(p, ['regulation', 'Regulation'])),
                main_competitors: normalizeExtractedData(getAnyKey(p, ['main_competitors', 'mainCompetitors', 'Main Competitors'])),
                main_customers: normalizeExtractedData(getAnyKey(p, ['main_customers', 'mainCustomers', 'Main Customers'])),
                main_brands: normalizeExtractedData(getAnyKey(p, ['main_brands', 'mainBrands', 'Main Brands'])),
                estimated_revenues: normalizeExtractedData(getAnyKey(p, ['estimated_revenues', 'estimatedRevenues', 'Estimated Revenues'])),
                market_share: normalizeExtractedData(getAnyKey(p, ['market_share', 'marketShare', 'Market Share'])),
              }))
            : []
    };
}

export const analyzeCompany = async (
  companyName: string,
  language: Language
): Promise<CompanyAnalysis> => {

  const prompt = `
    Target Company: "${companyName}"
    Output Language: ${language}
    
    **TASK**: Generate a valuation analysis.
    
    **REQUIRED RESEARCH**:
    1. Incorporation Details & Description (Wiki/IR).
    2. Employee Count (Latest Report).
    3. Products: **CRITICAL: You MUST thoroughly review the Target Company's OFFICIAL WEBSITE to retrieve a COMPLETE and exhaustive list of all their products and services. Do not provide a partial list.** For EACH product/service, find Business Model, Market, Regulations, Competitors, Customers, Brands/Commercial Names, Estimated Revenues (ADD SUCH ESTIMATION IF AND ONLY IF THERE IS A VALID SOURCE. OTHERWISE, EXPLICITLY MENTION THAT THERE IS NO VALID SOURCE), and Market Share.
    4. Transactions: Recent M&A or Funding.
    5. Controversies: Legal issues, fraud, etc.

    **CITATION INSTRUCTION**:
    - You must include a Source for every fact.
    - **PREFERRED**: Use Wikipedia or Company IR page links.
    - **FALLBACK**: If you don't have a stable link, construct a Google Search URL: "https://www.google.com/search?q=..."
    
    **OUTPUT**:
    Produce a SINGLE JSON object matching the template.
  `;

  try {
    const response = await ai.models.generateContent({
      model: MODEL_ID,
      contents: prompt,
      config: {
        tools: [{ googleSearch: {} }],
        systemInstruction: SYSTEM_INSTRUCTION,
        responseMimeType: "application/json",
        thinkingConfig: { thinkingBudget: 8192 } 
      },
    });

    const text = response.text;
    if (!text) {
      throw new Error("No response generated from Gemini.");
    }

    let cleanedText = text.trim();
    if (cleanedText.startsWith("```json")) {
        cleanedText = cleanedText.replace(/^```json/, "").replace(/```$/, "");
    } else if (cleanedText.startsWith("```")) {
        cleanedText = cleanedText.replace(/^```/, "").replace(/```$/, "");
    }
    
    const firstOpen = cleanedText.indexOf('{');
    const lastClose = cleanedText.lastIndexOf('}');
    if (firstOpen !== -1 && lastClose !== -1 && lastClose > firstOpen) {
      cleanedText = cleanedText.substring(firstOpen, lastClose + 1);
    }

    try {
        const rawJson = JSON.parse(cleanedText);
        return normalizeAnalysis(rawJson);
    } catch (parseError) {
        console.error("JSON Parse Failed. Text was:", cleanedText);
        throw new Error("Failed to parse AI response. The model output was not valid JSON.");
    }

  } catch (error) {
    console.error("Error generating company analysis:", error);
    throw error;
  }
};