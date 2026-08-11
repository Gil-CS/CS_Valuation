// Type definitions matching the specific schema requirements

// <source> (tuple[str, str]) -> [name, url]
export type Source = [string, string];

// <extracted_data> (tuple[str, List[source]]) -> [content, sources]
export type ExtractedData = [string, Source[]];

// <product_or_service>
export interface ProductOrService {
  name: string; // Added explicit name field
  description: ExtractedData;
  business_model: ExtractedData;
  target_market: ExtractedData;
  regulation: ExtractedData;
  main_competitors: ExtractedData;
  main_customers: ExtractedData;
  main_brands: ExtractedData;
  estimated_revenues: ExtractedData;
  market_share: ExtractedData;
}

// <transaction> and <controversy> are just ExtractedData aliases in the schema structure
export type Transaction = ExtractedData;
export type Controversy = ExtractedData;

// <JSON_structure>
export interface CompanyAnalysis {
  company_name: string;
  country_and_incorporation: ExtractedData;
  number_of_employees: ExtractedData;
  products_and_services: ProductOrService[];
  transactions: Transaction[];
  controversies: Controversy[];
  company_description: string; // The comprehensive 2-paragraph description
}

export type Language = 'English' | 'Hebrew';