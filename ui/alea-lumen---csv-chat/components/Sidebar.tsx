
import React, { useState } from 'react';
import { Settings, FileSpreadsheet, Trash2, Moon, Sun, Info, Eye } from 'lucide-react';
import { CSVMeta, Delimiter, Encoding } from '../types';

interface SidebarProps {
  systemPrompt: string;
  setSystemPrompt: (val: string) => void;
  isDarkMode: boolean;
  setIsDarkMode: (val: boolean) => void;
  clearChat: () => void;
  clearCSV: () => void;
  onFileUpload: (file: File, config: { sep: Delimiter; encoding: Encoding }) => void;
  csvMeta: CSVMeta | null;
  csvContext: string;
  csvColumns: string[];
  selectedColumns: string[];
  setSelectedColumns: (cols: string[]) => void;
  maxRows: number;
  setMaxRows: (rows: number) => void;
  contextMode: 'json' | 'csv';
  setContextMode: (mode: 'json' | 'csv') => void;
}

const Sidebar: React.FC<SidebarProps> = ({
  systemPrompt,
  setSystemPrompt,
  isDarkMode,
  setIsDarkMode,
  clearChat,
  clearCSV,
  onFileUpload,
  csvMeta,
  csvContext,
  csvColumns,
  selectedColumns,
  setSelectedColumns,
  maxRows,
  setMaxRows,
  contextMode,
  setContextMode
}) => {
  const [sep, setSep] = useState<Delimiter>(',');
  const [encoding, setEncoding] = useState<Encoding>('utf-8');
  const [showContext, setShowContext] = useState(false);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      onFileUpload(e.target.files[0], { sep, encoding });
    }
  };

  const bgColor = isDarkMode ? 'bg-slate-900' : 'bg-white';
  const textColor = isDarkMode ? 'text-slate-200' : 'text-slate-800';
  const borderColor = isDarkMode ? 'border-slate-700' : 'border-slate-200';
  const inputBg = isDarkMode ? 'bg-slate-800' : 'bg-slate-50';

  return (
    <div className={`w-80 h-full flex flex-col border-r ${bgColor} ${textColor} ${borderColor} transition-colors duration-300 overflow-y-auto p-4 space-y-6 scrollbar-thin`}>
      <div className="flex items-center gap-2 mb-2">
        <Settings className="w-5 h-5 text-blue-500" />
        <h2 className="text-lg font-bold">Configurações</h2>
      </div>

      <div className="space-y-2">
        <label className="text-sm font-medium opacity-80">Instrução base do assistente</label>
        <textarea
          value={systemPrompt}
          onChange={(e) => setSystemPrompt(e.target.value)}
          placeholder="Ex: responda em português e cite dados do CSV quando possível."
          className={`w-full h-32 p-3 text-sm rounded-lg border focus:ring-2 focus:ring-blue-500 outline-none transition-all ${inputBg} ${borderColor}`}
        />
      </div>

      <div className="space-y-4">
        <h3 className="text-sm font-semibold uppercase tracking-wider opacity-60">Aparência e Sessão</h3>
        <div className="flex items-center justify-between">
          <span className="text-sm">Modo Escuro</span>
          <button 
            onClick={() => setIsDarkMode(!isDarkMode)}
            className={`p-2 rounded-full ${isDarkMode ? 'bg-slate-700 text-yellow-400' : 'bg-slate-100 text-slate-600'}`}
          >
            {isDarkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>
        
        <div className="grid grid-cols-2 gap-2">
          <button 
            onClick={clearChat}
            className="flex items-center justify-center gap-2 py-2 px-3 text-xs bg-red-500/10 text-red-500 rounded-md hover:bg-red-500/20 transition-all font-medium"
          >
            <Trash2 className="w-3.5 h-3.5" /> Limpar Chat
          </button>
          <button 
            onClick={clearCSV}
            className="flex items-center justify-center gap-2 py-2 px-3 text-xs bg-orange-500/10 text-orange-500 rounded-md hover:bg-orange-500/20 transition-all font-medium"
          >
            <Trash2 className="w-3.5 h-3.5" /> Limpar CSV
          </button>
        </div>
      </div>

      <div className="border-t pt-6 space-y-4 border-slate-700/30">
        <div className="flex items-center gap-2">
          <FileSpreadsheet className="w-5 h-5 text-green-500" />
          <h3 className="text-sm font-bold">Dados do CSV</h3>
        </div>

        <div className="grid grid-cols-1 gap-3">
          <div className="space-y-1">
            <label className="text-xs opacity-70">Separador</label>
            <select 
              value={sep} 
              onChange={(e) => setSep(e.target.value as Delimiter)}
              className={`w-full p-2 text-sm rounded border ${inputBg} ${borderColor}`}
            >
              <option value=",">Vírgula (,)</option>
              <option value=";">Ponto e vírgula (;)</option>
              <option value="\t">Tabulação (\t)</option>
              <option value="|">Pipe (|)</option>
            </select>
          </div>
          <div className="space-y-1">
            <label className="text-xs opacity-70">Encoding</label>
            <select 
              value={encoding} 
              onChange={(e) => setEncoding(e.target.value as Encoding)}
              className={`w-full p-2 text-sm rounded border ${inputBg} ${borderColor}`}
            >
              <option value="utf-8">UTF-8</option>
              <option value="latin-1">Latin-1</option>
            </select>
          </div>
        </div>

        <div className={`border-2 border-dashed rounded-lg p-4 transition-all hover:border-blue-500 text-center ${borderColor}`}>
          <label className="cursor-pointer block">
            <input type="file" accept=".csv" className="hidden" onChange={handleFileChange} />
            <div className="flex flex-col items-center gap-2">
              <FileSpreadsheet className="w-8 h-8 opacity-40" />
              <span className="text-xs font-medium">Clique para enviar CSV</span>
            </div>
          </label>
        </div>

        {csvMeta ? (
          <div className="space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
            <div className="p-3 bg-green-500/10 rounded-lg border border-green-500/30">
              <div className="flex items-center gap-2 mb-1 text-green-600">
                <Info className="w-4 h-4" />
                <span className="text-xs font-bold uppercase">Carregado</span>
              </div>
              <p className="text-xs">Linhas: {csvMeta.rows}</p>
              <p className="text-xs">Colunas: {csvMeta.columns.length}</p>
            </div>

            <div className="space-y-2">
              <label className="text-xs font-semibold opacity-70">Colunas no Contexto</label>
              <div className={`max-h-32 overflow-y-auto p-2 border rounded ${inputBg} ${borderColor}`}>
                {csvColumns.map(col => (
                  <label key={col} className="flex items-center gap-2 text-xs py-1 cursor-pointer">
                    <input 
                      type="checkbox" 
                      checked={selectedColumns.includes(col)}
                      onChange={(e) => {
                        if (e.target.checked) setSelectedColumns([...selectedColumns, col]);
                        else setSelectedColumns(selectedColumns.filter(c => c !== col));
                      }}
                      className="rounded text-blue-500"
                    />
                    <span className="truncate">{col}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-xs opacity-70">
                <span>Max linhas para contexto</span>
                <span>{maxRows}</span>
              </div>
              <input 
                type="range" 
                min="1" 
                max={Math.min(200, csvMeta.rows)} 
                value={maxRows}
                onChange={(e) => setMaxRows(Number(e.target.value))}
                className="w-full accent-blue-500"
              />
            </div>

            <div className="space-y-2">
              <label className="text-xs opacity-70">Modo de contexto</label>
              <div className="flex bg-slate-100 dark:bg-slate-800 rounded-md p-1">
                <button 
                  onClick={() => setContextMode('json')}
                  className={`flex-1 py-1.5 text-xs rounded transition-all ${contextMode === 'json' ? 'bg-white dark:bg-slate-700 shadow-sm font-bold' : 'opacity-60'}`}
                >
                  JSON
                </button>
                <button 
                  onClick={() => setContextMode('csv')}
                  className={`flex-1 py-1.5 text-xs rounded transition-all ${contextMode === 'csv' ? 'bg-white dark:bg-slate-700 shadow-sm font-bold' : 'opacity-60'}`}
                >
                  CSV
                </button>
              </div>
            </div>

            <button 
              onClick={() => setShowContext(!showContext)}
              className="w-full flex items-center justify-center gap-2 py-2 text-xs bg-slate-100 dark:bg-slate-800 rounded hover:bg-slate-200 dark:hover:bg-slate-700 transition-all"
            >
              <Eye className="w-3.5 h-3.5" /> 
              {showContext ? 'Ocultar Contexto' : 'Visualizar Contexto'}
            </button>

            {showContext && (
              <pre className="text-[10px] p-2 bg-black text-green-400 rounded overflow-x-auto max-h-40 font-mono">
                {csvContext}
              </pre>
            )}
          </div>
        ) : (
          <p className="text-center text-xs opacity-40 py-4">Nenhum CSV carregado.</p>
        )}
      </div>
    </div>
  );
};

export default Sidebar;
