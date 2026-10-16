import React, { useState, useCallback } from "react";
import { Info } from "lucide-react";

interface MatrixProps {
  requirements: any[];
  links: any[];
  onToggleLink: (sourceId: string, targetId: string, exists: boolean) => void;
  onAcceptLink?: (linkId: string) => void;
}

const TraceabilityMatrix: React.FC<MatrixProps> = ({
  requirements,
  links,
  onToggleLink,
  onAcceptLink,
}) => {
  const [hoveredRow, setHoveredRow] = useState<string | null>(null);
  const [hoveredCol, setHoveredCol] = useState<string | null>(null);
  const [tooltipData, setTooltipData] = useState<any>(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    setTooltipPos({ x: e.clientX, y: e.clientY });
  }, []);

  return (
    <div className="relative">
      <div className="overflow-x-auto rounded-lg border border-gray-200 shadow-md max-h-[700px]">
        <table className="min-w-full border-separate border-spacing-0 bg-white">
          <thead className="sticky top-0 z-20">
            <tr>
              <th className="sticky left-0 top-0 z-30 border border-gray-200 p-4 bg-gray-100 text-xs font-black text-blue-800 uppercase tracking-widest text-center min-w-[120px] shadow-[2px_2px_5px_rgba(0,0,0,0.05)]">
                Requirement <br /> ↓ Source \ Target →
              </th>
              {requirements.map((r) => (
                <th
                  key={r._id}
                  className={`border border-gray-200 p-0 h-40 bg-gray-50 transition-colors duration-200 min-w-[40px] relative ${hoveredCol === r._id ? "bg-blue-100" : ""}`}
                  title={`${r.custom_id}: ${r.text}`}
                >
                  <div
                    className="absolute bottom-4 left-1/2 -translate-x-1/2 vertical-text font-bold text-[11px] text-gray-700 tracking-tighter whitespace-nowrap"
                    style={{
                      writingMode: "vertical-rl",
                      transform: "rotate(180deg)",
                    }}
                  >
                    {r.custom_id}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {requirements.map((r1) => (
              <tr
                key={r1._id}
                onMouseEnter={() => setHoveredRow(r1._id)}
                onMouseLeave={() => setHoveredRow(null)}
                className="transition-colors duration-150"
              >
                <td
                  className={`sticky left-0 z-10 border border-gray-200 p-3 font-bold text-xs bg-gray-50 text-gray-800 shadow-[2px_0_5px_rgba(0,0,0,0.03)] transition-colors duration-200 ${hoveredRow === r1._id ? "bg-blue-100" : ""}`}
                  title={`${r1.custom_id}: ${r1.text}`}
                >
                  {r1.custom_id}
                </td>
                {requirements.map((r2) => {
                  const link = links.find(
                    (l) =>
                      (l.source_id === r1._id && l.target_id === r2._id) ||
                      (l.source_id === r2._id && l.target_id === r1._id),
                  );
                  const hasLink = !!link;
                  const isPreview =
                    hasLink &&
                    link.tracing_run_id !== null &&
                    link.is_applied !== true;
                  const isSame = r1._id === r2._id;

                  const isHighlighted =
                    hoveredRow === r1._id || hoveredCol === r2._id;

                  const handleClick = () => {
                    if (isSame) return;
                    if (isPreview && onAcceptLink) {
                      onAcceptLink(link._id);
                    } else {
                      onToggleLink(r1._id, r2._id, hasLink);
                    }
                  };

                  return (
                    <td
                      key={r2._id}
                      onMouseEnter={(e) => {
                        setHoveredCol(r2._id);
                        if (!isSame) {
                          setTooltipData({ r1, r2, link });
                          setTooltipPos({ x: e.clientX, y: e.clientY });
                        }
                      }}
                      onMouseMove={handleMouseMove}
                      onMouseLeave={() => {
                        setHoveredCol(null);
                        setTooltipData(null);
                      }}
                      onClick={handleClick}
                      className={`
                        border border-gray-100 p-2 text-center cursor-pointer transition-all duration-200 text-sm font-bold
                        ${hasLink ? (isPreview ? "bg-amber-500/20 text-amber-700 border-amber-300 border-2 border-dashed" : "bg-blue-600 text-white hover:bg-blue-700") : "text-transparent hover:bg-blue-50"} 
                        ${isSame ? "bg-gray-100 cursor-not-allowed text-gray-300" : ""}
                        ${!isSame && isHighlighted && !hasLink ? "bg-blue-50/50 text-blue-300" : ""}
                        ${!isSame && hoveredRow === r1._id && hoveredCol === r2._id ? "ring-2 ring-inset ring-blue-400 z-10" : ""}
                      `}
                    >
                      {isSame ? "—" : hasLink ? (isPreview ? "?" : "X") : "+"}
                    </td>
                  );
                })}
              </tr>
            ))}
            {requirements.length === 0 && (
              <tr>
                <td
                  colSpan={requirements.length + 1}
                  className="p-12 text-center text-gray-400 italic bg-gray-50"
                >
                  Upload requirements to see the matrix
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {tooltipData && (
        <div
          className="fixed z-[100] bg-gray-900 text-white p-4 rounded-lg shadow-2xl max-w-sm text-xs pointer-events-none animate-in fade-in zoom-in duration-150 border border-gray-700 backdrop-blur-sm"
          style={{
            left: tooltipPos.x + 20,
            top: tooltipPos.y + 20,
          }}
        >
          <div className="space-y-3">
            <div className="flex justify-between items-center border-b border-gray-700 pb-2 mb-2">
              <div className="flex items-center gap-2">
                <span className="bg-blue-600 px-2 py-0.5 rounded text-[10px] font-bold">
                  {tooltipData.r1.custom_id}
                </span>
                <span className="text-gray-400">↔</span>
                <span className="bg-blue-600 px-2 py-0.5 rounded text-[10px] font-bold">
                  {tooltipData.r2.custom_id}
                </span>
              </div>
              <div className="text-right">
                <div className="text-[10px] text-gray-500 uppercase font-bold tracking-wider">
                  Similarity
                </div>
                <div
                  className={`text-sm font-black ${tooltipData.link ? "text-green-400" : "text-gray-500"}`}
                >
                  {tooltipData.link
                    ? tooltipData.link.method === "Manual" ||
                      tooltipData.link.method === "Ручний"
                      ? "MANUAL"
                      : tooltipData.link.similarity_score.toFixed(4)
                    : "NO LINK"}
                </div>
              </div>
            </div>

            <div>
              <div className="text-blue-400 font-bold mb-1 flex items-center gap-1">
                <Info size={12} /> {tooltipData.r1.custom_id} content:
              </div>
              <p className="text-gray-300 line-clamp-3 italic">
                "{tooltipData.r1.text}"
              </p>
            </div>

            <div>
              <div className="text-blue-400 font-bold mb-1 flex items-center gap-1">
                <Info size={12} /> {tooltipData.r2.custom_id} content:
              </div>
              <p className="text-gray-300 line-clamp-3 italic">
                "{tooltipData.r2.text}"
              </p>
            </div>

            {!tooltipData.link && (
              <div className="pt-1 text-[10px] text-gray-500 italic">
                Click to create a manual link
              </div>
            )}
            {tooltipData.link?.is_applied === false &&
              tooltipData.link?.tracing_run_id && (
                <div className="pt-1 text-[10px] text-amber-400 font-bold animate-pulse">
                  Click to accept this suggested link
                </div>
              )}
          </div>
        </div>
      )}
    </div>
  );
};

export default TraceabilityMatrix;
