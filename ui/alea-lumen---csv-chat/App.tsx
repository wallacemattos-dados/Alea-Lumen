
import React, { useState, useEffect, useCallback } from 'react';
import { Send, Bot, User, Loader2, Database, AlertCircle } from 'lucide-react';
import Sidebar from './components/Sidebar';
import { Message, CSVMeta, Delimiter, Encoding } from './types';
import { callGemini } from './services/geminiService';

const App: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [systemPrompt, setSystemPrompt] = useState('Você é um assistente analista de dados. Responda em português.');
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const [csvData, setCsvData] = useState<any[] | null>(null);
  const [csvColumns, setCsvColumns] = useState<string[]>([]);
  const [selectedColumns, setSelectedColumns] = useState<string[]>([]);
  const [maxRows, setMaxRows] = useState(20);
  const [contextMode, setContextMode] = useState<'json' | 'csv'>('json');
  const [csvContext, setCsvContext] = useState('');
  const [csvMeta, setCsvMeta] = useState<CSVMeta | null>(null);

  // CSV Parsing
  const handleFileUpload = (file: File, config: { sep: Delimiter; encoding: Encoding }) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      const text = e.target?.result as string;
      const lines = text.split(/\r?\n/);
      const headers = lines[0].split(config.sep).map(h => h.trim());
      
      const parsedData = lines.slice(1)
        .filter(line => line.trim().length > 0)
        .map(line => {
          const values = line.split(config.sep);
          const obj: any = {};
          headers.forEach((header, i) => {
            obj[header] = values[i]?.trim() || '';
          });
          return obj;
        });

      setCsvData(parsedData);
      setCsvColumns(headers);
      setSelectedColumns(headers);
      setCsvMeta({
        rows: parsedData.length,
        columns: headers,
        selected_columns: headers,
        context_rows: Math.min(maxRows, parsedData.length),
        context_mode: contextMode
      });
    };
    reader.readAsText(file, config.encoding);
  };

  // Re-build context whenever relevant states change
  useEffect(() => {
    if (!csvData) {
      setCsvContext('');
      setCsvMeta(null);
      return;
    }

    const filteredData = csvData.slice(0, maxRows).map(row => {
      const filteredRow: any = {};
      selectedColumns.forEach(col => {
        filteredRow[col] = row[col];
      });
      return filteredRow;
    });

    let contextString = '';
    if (contextMode === 'json') {
      contextString = JSON.stringify(filteredData, null, 2);
    } else {
      const header = selectedColumns.join(',');
      const rows = filteredData.map(row => selectedColumns.map(col => row[col]).join(',')).join('\n');
      contextString = `${header}\n${rows}`;
    }

    setCsvContext(contextString);
    setCsvMeta({
      rows: csvData.length,
      columns: csvColumns,
      selected_columns: selectedColumns,
      context_rows: filteredData.length,
      context_mode: contextMode
    });
  }, [csvData, selectedColumns, maxRows, contextMode, csvColumns]);

  const handleSendMessage = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await callGemini(input, messages, systemPrompt, csvContext);
      setMessages(prev => [...prev, { role: 'assistant', content: response }]);
    } catch (error) {
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: `Houve um erro ao processar sua solicitação: ${error instanceof Error ? error.message : String(error)}` 
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const clearChat = () => setMessages([]);
  const clearCSV = () => {
    setCsvData(null);
    setCsvColumns([]);
    setSelectedColumns([]);
    setCsvContext('');
    setCsvMeta(null);
  };

  const bgColor = isDarkMode ? 'bg-slate-950' : 'bg-slate-50';
  const chatBg = isDarkMode ? 'bg-slate-900/50' : 'bg-white';
  const textColor = isDarkMode ? 'text-slate-200' : 'text-slate-800';
  const borderColor = isDarkMode ? 'border-slate-800' : 'border-slate-200';

  return (
    <div className={`flex h-screen w-full ${bgColor} ${textColor} transition-colors duration-300 overflow-hidden`}>
      <Sidebar 
        systemPrompt={systemPrompt}
        setSystemPrompt={setSystemPrompt}
        isDarkMode={isDarkMode}
        setIsDarkMode={setIsDarkMode}
        clearChat={clearChat}
        clearCSV={clearCSV}
        onFileUpload={handleFileUpload}
        csvMeta={csvMeta}
        csvContext={csvContext}
        csvColumns={csvColumns}
        selectedColumns={selectedColumns}
        setSelectedColumns={setSelectedColumns}
        maxRows={maxRows}
        setMaxRows={setMaxRows}
        contextMode={contextMode}
        setContextMode={setContextMode}
      />

      <main className="flex-1 flex flex-col h-full relative overflow-hidden">
        {/* Header */}
        <header className={`p-4 border-b flex items-center justify-between ${chatBg} ${borderColor} backdrop-blur-md sticky top-0 z-10`}>
          <div>
            <h1 className="text-xl font-bold tracking-tight">Alea Lumen <span className="text-blue-500 font-normal">Chat</span></h1>
            <p className="text-xs opacity-60">Analyze seu CSV com o poder da IA Gemini</p>
          </div>
          {csvMeta && (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-blue-500/10 text-blue-500 rounded-full border border-blue-500/20 text-xs font-medium">
              <Database className="w-3.5 h-3.5" />
              {csvMeta.rows} linhas ativas
            </div>
          )}
        </header>

        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto p-4 md:p-8 space-y-6 scroll-smooth">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center space-y-4 opacity-40">
              <Bot className="w-16 h-16" />
              <div className="text-center">
                <p className="text-lg font-medium">Bem-vindo ao Alea Lumen</p>
                <p className="text-sm">Suba um arquivo CSV para começar a explorar seus dados.</p>
              </div>
            </div>
          ) : (
            messages.map((msg, i) => (
              <div key={i} className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-in fade-in slide-in-from-bottom-2`}>
                <div className={`flex gap-3 max-w-[85%] ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${msg.role === 'user' ? 'bg-blue-600 text-white' : 'bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300'}`}>
                    {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                  </div>
                  <div className={`p-4 rounded-2xl text-sm leading-relaxed shadow-sm ${msg.role === 'user' ? 'bg-blue-600 text-white rounded-tr-none' : `${chatBg} ${borderColor} border rounded-tl-none`}`}>
                    <pre className="whitespace-pre-wrap font-sans">{msg.content}</pre>
                  </div>
                </div>
              </div>
            ))
          )}
          {isLoading && (
            <div className="flex gap-4 animate-pulse">
              <div className="w-8 h-8 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center">
                <Loader2 className="w-4 h-4 animate-spin text-slate-400" />
              </div>
              <div className={`p-4 rounded-2xl rounded-tl-none text-sm border ${chatBg} ${borderColor}`}>
                Pensando...
              </div>
            </div>
          )}
        </div>

        {/* Info Banner if no CSV */}
        {!csvMeta && messages.length > 0 && (
          <div className="px-6 py-2 bg-amber-500/10 text-amber-500 text-xs flex items-center gap-2 border-t border-amber-500/20">
            <AlertCircle className="w-3.5 h-3.5" />
            Nenhum CSV carregado. O chat está operando sem contexto de dados.
          </div>
        )}

        {/* Input Area */}
        <div className={`p-4 md:p-6 border-t ${chatBg} ${borderColor}`}>
          <div className="max-w-4xl mx-auto relative group">
            <textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSendMessage();
                }
              }}
              placeholder="Pergunte algo sobre seus dados..."
              className={`w-full p-4 pr-16 rounded-2xl border outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-sm resize-none ${isDarkMode ? 'bg-slate-800 border-slate-700' : 'bg-white border-slate-200'}`}
            />
            <button
              onClick={handleSendMessage}
              disabled={!input.trim() || isLoading}
              className={`absolute right-3 top-1/2 -translate-y-1/2 p-2 rounded-xl bg-blue-600 text-white transition-all hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:bg-blue-600`}
            >
              {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
            </button>
          </div>
          <p className="text-[10px] text-center mt-3 opacity-40">
            Alea Lumen utiliza Gemini Pro. A IA pode cometer erros em cálculos complexos. Verifique os dados.
          </p>
        </div>
      </main>
    </div>
  );
};

export default App;
