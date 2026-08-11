import React, { useState } from 'react';
import { analyzeCompany } from './services/geminiService';
import { CompanyAnalysis, Language } from './types';
import { DataCard } from './components/DataCard';
import { SourceBadge } from './components/SourceBadge';
import { 
  Search, 
  Globe, 
  Briefcase, 
  AlertTriangle, 
  TrendingUp, 
  Code,
  Loader2,
  Building2,
  Download,
  Printer,
  X
} from 'lucide-react';

const translations = {
  English: {
    title: "Company Valuation Analysis",
    subtitle: "Enter a target company name to receive a comprehensive AI-powered analysis with citations.",
    placeholder: "e.g. Apple Inc, Tesla, StartupName...",
    error: "Failed to generate analysis. Please try again later or check your API key quotas.",
    download: "Download JSON",
    print: "Print JSON",
    printBtn: "Print",
    closePreview: "Close Preview",
    printPreviewTitle: "Print Preview",
    viewAnalysis: "View Analysis",
    viewJson: "View Raw JSON",
    targetAnalysis: "Valuation Target Analysis",
    country: "Country & Incorporation",
    employees: "Number of Employees",
    products: "Products & Services",
    description: "Description",
    businessModel: "Business Model",
    targetMarket: "Target Market",
    regulation: "Regulation",
    competitors: "Main Competitors",
    customers: "Main Customers",
    brands: "Main Brands",
    estimatedRevenues: "Estimated Revenues",
    marketShare: "Market Share",
    transactions: "Key Transactions",
    transaction: "Transaction",
    noTransactions: "No major recent transactions found.",
    controversies: "Controversies & Risks",
    item: "Item",
    noControversies: "No significant controversies found.",
    type: "Type",
    date: "Date",
    targetOrAcquirer: "Target/Acquirer",
    dealSize: "Deal Size",
    issue: "Issue",
    impact: "Impact"
  },
  Hebrew: {
    title: "ניתוח שווי חברה",
    subtitle: "הזן שם של חברת יעד לקבלת ניתוח מבוסס AI עם מקורות.",
    placeholder: "למשל Apple Inc, Tesla, שם חברה...",
    error: "אירעה שגיאה ביצירת הניתוח. אנא נסה שוב מאוחר יותר או בדוק את מכסת ה-API שלך.",
    download: "הורד JSON",
    print: "הדפס JSON",
    printBtn: "הדפס",
    closePreview: "סגור תצוגה מקדימה",
    printPreviewTitle: "תצוגה מקדימה של הדפסה",
    viewAnalysis: "צפה בניתוח",
    viewJson: "צפה ב-JSON גולמי",
    targetAnalysis: "ניתוח חברת יעד",
    country: "מדינה והתאגדות",
    employees: "מספר עובדים",
    products: "מוצרים ושירותים",
    description: "תיאור",
    businessModel: "מודל עסקי",
    targetMarket: "שוק יעד",
    regulation: "רגולציה",
    competitors: "מתחרים עיקריים",
    customers: "לקוחות עיקריים",
    brands: "מותגים עיקריים",
    estimatedRevenues: "הכנסות משוערות",
    marketShare: "נתח שוק",
    transactions: "עסקאות מרכזיות",
    transaction: "עסקה",
    noTransactions: "לא נמצאו עסקאות גדולות לאחרונה.",
    controversies: "מחלוקות וסיכונים",
    item: "פריט",
    noControversies: "לא נמצאו מחלוקות משמעותיות.",
    type: "סוג",
    date: "תאריך",
    targetOrAcquirer: "יעד/רוכש",
    dealSize: "היקף העסקה",
    issue: "סוגיה",
    impact: "השפעה"
  }
};

const App: React.FC = () => {
  const [companyName, setCompanyName] = useState('');
  const [language, setLanguage] = useState<Language>('English');
  const [isLoading, setIsLoading] = useState(false);
  const [analysis, setAnalysis] = useState<CompanyAnalysis | null>(null);
  const [showJson, setShowJson] = useState(false);
  const [showPrintPreview, setShowPrintPreview] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const t = translations[language];

  const getPrintStyles = () => `
    @page { size: A4; margin: 20mm; }
    body { 
      font-family: 'Inter', system-ui, -apple-system, sans-serif; 
      margin: 0; 
      padding: 0; 
      font-size: 11pt; 
      line-height: 1.6;
      background: white;
      color: #1a1a1a;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .print-only-container {
      font-family: 'Inter', system-ui, -apple-system, sans-serif; 
      margin: 0; 
      padding: 0; 
      font-size: 11pt; 
      line-height: 1.6;
      background: white;
      color: #1a1a1a;
    }
    .container {
      max-width: 800px;
      margin: 0 auto;
    }
    h1 { font-size: 24pt; margin-bottom: 20pt; border-bottom: 2pt solid #e5e7eb; padding-bottom: 10pt; color: #111827; }
    h2 { font-size: 16pt; margin-top: 24pt; margin-bottom: 12pt; color: #1f2937; }
    h3 { font-size: 14pt; margin-top: 16pt; margin-bottom: 8pt; color: #374151; }
    .section { margin-bottom: 24pt; }
    .card { 
      background: #f9fafb; 
      border: 1px solid #e5e7eb; 
      border-radius: 8px; 
      padding: 12pt; 
      margin-bottom: 12pt;
      break-inside: avoid;
    }
    .source {
      display: inline-block;
      font-size: 8pt;
      background: #f3f4f6;
      padding: 2px 6px;
      border-radius: 4px;
      color: #6b7280;
      margin-left: 4px;
      text-decoration: none;
    }
    [dir="rtl"] .source { margin-left: 0; margin-right: 4px; }
    strong { font-weight: 600; color: #111827; }
    p { margin-top: 0; margin-bottom: 8pt; }
    .facts {
      display: flex;
      gap: 20pt;
      margin-bottom: 20pt;
    }
    .fact {
      flex: 1;
      background: #f8fafc;
      padding: 12pt;
      border-radius: 8px;
      border: 1px solid #e2e8f0;
    }
    .fact-title { font-size: 14pt; font-weight: bold; color: #111827; margin-bottom: 6pt; }
    .fact-value { font-size: 11pt; font-weight: normal; color: #374151; }
    @media print {
      .no-print { display: none !important; }
      body { padding: 0; }
    }
  `;

  const getPrintContentHtml = () => {
    if (!analysis) return '';
    const renderFact = (extData: [string, [string, string][] ]) => {
      if (!extData) return '';
      const [content, sources] = extData;
      const sourcesHtml = sources?.map((s) => `<a href="${s[1]}" class="source" target="_blank">[${s[0]}]</a>`).join(' ') || '';
      return `${content} ${sourcesHtml}`;
    };

    return `
      <div class="print-only-container container">
        <h1>${analysis.company_name} - ${t.targetAnalysis}</h1>
        
        <div class="section">
          <h2>${t.description}</h2>
          <p>${analysis.company_description.replace(/\n/g, '<br/>')}</p>
        </div>

        <div class="facts section">
          <div class="fact">
            <div class="fact-title">${t.country}</div>
            <div class="fact-value">${renderFact(analysis.country_and_incorporation)}</div>
          </div>
          <div class="fact">
            <div class="fact-title">${t.employees}</div>
            <div class="fact-value">${renderFact(analysis.number_of_employees)}</div>
          </div>
        </div>

        <div class="section">
          <h2>${t.products}</h2>
          ${analysis.products_and_services.map(p => `
            <div class="card">
              <h3>${p.name}</h3>
              <p><strong>${t.description}:</strong> ${renderFact(p.description)}</p>
              <p><strong>${t.businessModel}:</strong> ${renderFact(p.business_model)}</p>
              <p><strong>${t.targetMarket}:</strong> ${renderFact(p.target_market)}</p>
              <p><strong>${t.regulation}:</strong> ${renderFact(p.regulation)}</p>
              <p><strong>${t.competitors}:</strong> ${renderFact(p.main_competitors)}</p>
              <p><strong>${t.customers}:</strong> ${renderFact(p.main_customers)}</p>
              <p><strong>${t.brands}:</strong> ${renderFact(p.main_brands)}</p>
              <p><strong>${t.estimatedRevenues}:</strong> ${renderFact(p.estimated_revenues)}</p>
              <p><strong>${t.marketShare}:</strong> ${renderFact(p.market_share)}</p>
            </div>
          `).join('')}
        </div>

        <div class="section">
          <h2>${t.transactions}</h2>
          ${analysis.transactions.length > 0 ? analysis.transactions.map((tx, idx) => `
            <div class="card">
              <h3>${t.transaction} ${idx + 1}</h3>
              <p>${renderFact(tx)}</p>
            </div>
          `).join('') : `<p>${t.noTransactions}</p>`}
        </div>

        <div class="section">
          <h2>${t.controversies}</h2>
          ${analysis.controversies.length > 0 ? analysis.controversies.map((c, idx) => `
            <div class="card">
              <h3>${t.item} ${idx + 1}</h3>
              <p>${renderFact(c)}</p>
            </div>
          `).join('') : `<p>${t.noControversies}</p>`}
        </div>
      </div>
    `;
  };

  const getPrintDocumentHtml = () => {
    const dir = language === 'Hebrew' ? 'rtl' : 'ltr';
    return `
      <!DOCTYPE html>
      <html dir="${dir}">
        <head>
          <meta charset="UTF-8">
          <style>${getPrintStyles()}</style>
        </head>
        <body>
          ${getPrintContentHtml()}
        </body>
      </html>
    `;
  };

  const handleDownloadJson = () => {
    if (!analysis) return;
    const jsonString = JSON.stringify(analysis, null, 2);
    const blob = new Blob([jsonString], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    
    // Create a safe identifier for the filename
    const safeName = analysis.company_name.replace(/[^a-z0-9]/gi, '_').toLowerCase();
    a.download = `${safeName}_analysis.json`;
    
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!companyName.trim()) return;

    setIsLoading(true);
    setError(null);
    setAnalysis(null);
    setShowJson(false);

    try {
      const result = await analyzeCompany(companyName, language);
      setAnalysis(result);
    } catch (err) {
      setError(t.error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <div dir={language === 'Hebrew' ? 'rtl' : 'ltr'} className="min-h-screen bg-slate-50 text-slate-900 font-sans print:hidden">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="bg-blue-600 p-2 rounded-lg">
              <TrendingUp className="text-white w-5 h-5" />
            </div>
            <h1 className="text-xl font-bold text-slate-800 hidden sm:block">
              ValuationHelper
            </h1>
          </div>
          
          <div className="flex items-center gap-4">
            <button
              onClick={() => setLanguage(prev => prev === 'English' ? 'Hebrew' : 'English')}
              className="flex items-center gap-2 px-3 py-1.5 text-sm font-medium text-slate-600 hover:text-blue-600 hover:bg-slate-100 rounded-md transition-colors"
            >
              <Globe className="w-4 h-4" />
              {language === 'English' ? 'English' : 'עברית'}
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Search Section */}
        <div className="max-w-2xl mx-auto mb-12 text-center">
          <h2 className="text-3xl font-extrabold text-slate-900 mb-4">
            {t.title}
          </h2>
          <p className="text-slate-500 mb-8">
            {t.subtitle}
          </p>
          
          <form onSubmit={handleSearch} className="relative flex items-center">
            <input
              type="text"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder={t.placeholder}
              className="w-full h-14 rtl:pr-5 rtl:pl-14 ltr:pl-5 ltr:pr-14 rounded-xl border-2 border-slate-200 shadow-sm text-lg focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 outline-none transition-all"
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={isLoading || !companyName.trim()}
              className="absolute rtl:left-2 rtl:right-auto ltr:right-2 ltr:left-auto top-2 bottom-2 aspect-square bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 text-white rounded-lg flex items-center justify-center transition-colors"
            >
              {isLoading ? <Loader2 className="w-6 h-6 animate-spin" /> : <Search className="w-6 h-6" />}
            </button>
          </form>
          {error && (
             <div className="mt-4 p-3 bg-red-50 text-red-600 rounded-lg text-sm border border-red-100 animate-fadeIn">
               {error}
             </div>
          )}
        </div>

        {/* Results Section */}
        {analysis && (
          <div className="space-y-8 animate-fadeIn pb-12">
            
            {/* Top Info Card */}
            <div className="bg-white rounded-2xl p-6 md:p-8 shadow-sm border border-slate-200">
              <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6 gap-4">
                <div>
                  <h2 className="text-3xl font-bold text-slate-900">{analysis.company_name}</h2>
                  <p className="text-slate-500 mt-1">{t.targetAnalysis}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={() => setShowPrintPreview(true)}
                    className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors"
                  >
                    <Printer className="w-4 h-4" />
                    <span className="hidden sm:inline">{t.print}</span>
                  </button>
                  <button
                    onClick={handleDownloadJson}
                    className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors"
                  >
                    <Download className="w-4 h-4" />
                    <span className="hidden sm:inline">{t.download}</span>
                  </button>
                  <button
                    onClick={() => setShowJson(!showJson)}
                    className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors"
                  >
                    <Code className="w-4 h-4" />
                    {showJson ? t.viewAnalysis : t.viewJson}
                  </button>
                </div>
              </div>

              {!showJson ? (
                <>
                  <div className="prose max-w-none text-slate-700 mb-8 bg-slate-50 p-6 rounded-xl border border-slate-100">
                    {analysis.company_description.split('\n').map((para, idx) => (
                      para.trim() && <p key={idx} className="mb-4 last:mb-0">{para}</p>
                    ))}
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <DataCard 
                      label={t.country} 
                      data={analysis.country_and_incorporation} 
                    />
                    <DataCard 
                      label={t.employees} 
                      data={analysis.number_of_employees} 
                    />
                  </div>
                </>
              ) : (
                <div className="bg-slate-900 rounded-xl p-4 overflow-x-auto">
                  <pre className="text-emerald-400 font-mono text-sm">
                    {JSON.stringify(analysis, null, 2)}
                  </pre>
                </div>
              )}
            </div>

            {!showJson && (
              <>
                {/* Products & Services */}
                <section>
                  <div className="flex items-center gap-3 mb-6">
                    <Briefcase className="w-6 h-6 text-blue-600" />
                    <h3 className="text-xl font-bold text-slate-900">{t.products}</h3>
                  </div>
                  
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {analysis.products_and_services.map((product, idx) => (
                      <div key={idx} className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden flex flex-col">
                        <div className="bg-slate-50 p-4 border-b border-slate-100">
                           <h4 className="font-semibold text-lg text-slate-800">
                             {product.name}
                           </h4>
                        </div>
                        <div className="p-4 space-y-4 flex-grow">
                          <DataCard label={t.description} data={product.description} className="bg-transparent border-none shadow-none p-0" />
                          <div className="h-px bg-slate-100" />
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                            <DataCard label={t.businessModel} data={product.business_model} className="bg-slate-50/50 p-3" />
                            <DataCard label={t.targetMarket} data={product.target_market} className="bg-slate-50/50 p-3" />
                          </div>
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                            <DataCard label={t.regulation} data={product.regulation} className="bg-slate-50/50 p-3" />
                            <DataCard label={t.marketShare} data={product.market_share} className="bg-slate-50/50 p-3" />
                          </div>
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                            <DataCard label={t.competitors} data={product.main_competitors} className="bg-slate-50/50 p-3" />
                            <DataCard label={t.customers} data={product.main_customers} className="bg-slate-50/50 p-3" />
                          </div>
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                            <DataCard label={t.brands} data={product.main_brands} className="bg-slate-50/50 p-3" />
                            <DataCard label={t.estimatedRevenues} data={product.estimated_revenues} className="bg-slate-50/50 p-3" />
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </section>

                {/* Transactions */}
                <section>
                   <div className="flex items-center gap-3 mb-6">
                    <Building2 className="w-6 h-6 text-emerald-600" />
                    <h3 className="text-xl font-bold text-slate-900">{t.transactions}</h3>
                  </div>
                  <div className="grid grid-cols-1 gap-4">
                    {analysis.transactions.length > 0 ? (
                      analysis.transactions.map((tx, idx) => (
                        <DataCard key={idx} label={`${t.transaction} ${idx + 1}`} data={tx} />
                      ))
                    ) : (
                      <div className="text-slate-500 italic p-4 bg-white rounded-lg border border-slate-200">{t.noTransactions}</div>
                    )}
                  </div>
                </section>

                {/* Controversies */}
                <section>
                   <div className="flex items-center gap-3 mb-6">
                    <AlertTriangle className="w-6 h-6 text-amber-600" />
                    <h3 className="text-xl font-bold text-slate-900">{t.controversies}</h3>
                  </div>
                  <div className="grid grid-cols-1 gap-4">
                    {analysis.controversies.length > 0 ? (
                      analysis.controversies.map((risk, idx) => (
                        <DataCard key={idx} label={`${t.item} ${idx + 1}`} data={risk} className="border-amber-100 bg-amber-50/30" />
                      ))
                    ) : (
                      <div className="text-slate-500 italic p-4 bg-white rounded-lg border border-slate-200">{t.noControversies}</div>
                    )}
                  </div>
                </section>
              </>
            )}
          </div>
        )}
        {/* Print Preview Modal */}
        {showPrintPreview && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4 animate-fadeIn">
            <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl h-[85vh] flex flex-col overflow-hidden relative">
              <div className="px-6 py-4 border-b border-slate-100 flex justify-between items-center bg-slate-50">
                <h3 className="font-bold text-lg text-slate-900">{t.printPreviewTitle}</h3>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => {
                      // Create a standalone HTML document for printing
                      const printHtml = getPrintDocumentHtml().replace(
                        '</body>',
                        '<script>window.onload = () => setTimeout(() => window.print(), 500);</script></body>'
                      );
                      const blob = new Blob([printHtml], { type: 'text/html;charset=utf-8' });
                      const url = URL.createObjectURL(blob);
                      
                      // Open it in a new tab
                      const a = document.createElement('a');
                      a.href = url;
                      a.target = '_blank';
                      // rel="noopener noreferrer" helps break out of certain sandbox constraints
                      a.rel = 'noopener noreferrer';
                      document.body.appendChild(a);
                      a.click();
                      document.body.removeChild(a);
                      
                      // Clean up
                      setTimeout(() => URL.revokeObjectURL(url), 10000);
                    }}
                    className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white hover:bg-blue-700 rounded-lg transition-colors font-medium text-sm"
                  >
                    <Printer className="w-4 h-4" />
                    {t.printBtn}
                  </button>
                  <button 
                    onClick={() => setShowPrintPreview(false)} 
                    className="text-slate-400 hover:text-slate-600 hover:bg-slate-200 p-2 rounded-lg transition-colors"
                    title={t.closePreview}
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>
              </div>
              <div className="flex-1 overflow-hidden bg-slate-100/50 p-6 md:p-8">
                  <div className="w-full h-full bg-white shadow-md border border-slate-200 rounded-xl overflow-hidden">
                    <iframe 
                      srcDoc={getPrintDocumentHtml()} 
                      className="w-full h-full border-0" 
                      title="Print Preview"
                    />
                  </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
    <div 
      dir={language === 'Hebrew' ? 'rtl' : 'ltr'} 
      className="hidden print:block" 
    >
      <style dangerouslySetInnerHTML={{ __html: getPrintStyles() }} />
      <div dangerouslySetInnerHTML={{ __html: getPrintContentHtml() }} />
    </div>
    </>
  );
};

export default App;