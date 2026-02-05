
export interface Message {
  role: 'user' | 'assistant';
  content: string;
}

export interface CSVMeta {
  rows: number;
  columns: string[];
  selected_columns: string[];
  context_rows: number;
  context_mode: 'json' | 'csv';
}

export interface AppState {
  messages: Message[];
  csvData: any[] | null;
  csvContext: string;
  csvMeta: CSVMeta | null;
  systemPrompt: string;
  isDarkMode: boolean;
}

export type Delimiter = ',' | ';' | '\t' | '|';
export type Encoding = 'utf-8' | 'latin-1';
