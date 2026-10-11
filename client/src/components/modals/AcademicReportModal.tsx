import React from "react";
import { TableIcon, X, Download } from "lucide-react";

interface AcademicReportModalProps {
  onClose: () => void;
  reportContent: string;
}

const AcademicReportModal: React.FC<AcademicReportModalProps> = ({
  onClose,
  reportContent,
}) => {
  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex justify-center items-center p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-4xl h-[90vh] flex flex-col">
        <div className="flex justify-between items-center p-6 border-b">
          <h2 className="text-xl font-black text-gray-800 flex items-center gap-2">
            <TableIcon className="text-blue-600" /> Науковий аналітичний звіт експериментів (ДСТУ 3008:2015)
          </h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-800">
            <X size={24} />
          </button>
        </div>
        
        <div className="flex-1 overflow-y-auto p-6 bg-gray-50">
          <pre className="whitespace-pre-wrap font-sans text-sm text-gray-800 bg-white p-6 rounded-lg border shadow-sm leading-relaxed">
            {reportContent}
          </pre>
        </div>
        
        <div className="p-4 border-t bg-gray-100 flex justify-end">
          <button
            onClick={() => {
              const blob = new Blob([reportContent], { type: "text/markdown" });
              const url = window.URL.createObjectURL(blob);
              const a = document.createElement("a");
              a.href = url;
              a.download = "EXPERIMENT_RESULTS.md";
              a.click();
              window.URL.revokeObjectURL(url);
            }}
            className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg font-bold hover:bg-blue-700 transition-colors shadow-sm text-sm"
          >
            <Download size={18} /> Завантажити звіт у форматі Markdown
          </button>
        </div>
      </div>
    </div>
  );
};

export default AcademicReportModal;
