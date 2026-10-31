import { useCallback } from "react";
import {
  useStore,
  getBezierPath,
  EdgeLabelRenderer,
  Position,
  type EdgeProps,
  type Node,
} from "reactflow";
import { X, Check } from "lucide-react";

function getHandleCoords(node: Node, position: Position) {
  const { x, y } = node.positionAbsolute || node.position;
  const { width, height } = node;

  if (width == null || height == null) {
    return { x: 0, y: 0 };
  }

  switch (position) {
    case Position.Top:
      return { x: x + width / 2, y };
    case Position.Bottom:
      return { x: x + width / 2, y: y + height };
    case Position.Left:
      return { x, y: y + height / 2 };
    case Position.Right:
      return { x: x + width, y: y + height / 2 };
    default:
      return { x: 0, y: 0 };
  }
}

function getBestHandlePair(source: Node, target: Node) {
  const positions = [
    Position.Top,
    Position.Bottom,
    Position.Left,
    Position.Right,
  ];
  let minDistance = Infinity;
  let bestPair = {
    sourcePos: Position.Bottom,
    targetPos: Position.Top,
    sx: 0,
    sy: 0,
    tx: 0,
    ty: 0,
  };

  positions.forEach((sp) => {
    const sc = getHandleCoords(source, sp);
    positions.forEach((tp) => {
      const tc = getHandleCoords(target, tp);
      const dist = Math.sqrt(
        Math.pow(sc.x - tc.x, 2) + Math.pow(sc.y - tc.y, 2),
      );
      if (dist < minDistance) {
        minDistance = dist;
        bestPair = {
          sourcePos: sp,
          targetPos: tp,
          sx: sc.x,
          sy: sc.y,
          tx: tc.x,
          ty: tc.y,
        };
      }
    });
  });

  return bestPair;
}

const SmartEdge = ({
  id,
  source,
  target,
  markerEnd,
  style,
  data,
  label,
}: EdgeProps) => {
  const sourceNode = useStore(
    useCallback((store) => store.nodeInternals.get(source), [source]),
  );
  const targetNode = useStore(
    useCallback((store) => store.nodeInternals.get(target), [target]),
  );
  const { onEdgeDelete, onEdgeAccept, onEdgeSelect } = data || {};

  if (!sourceNode || !targetNode) {
    return null;
  }

  const { sx, sy, tx, ty, sourcePos, targetPos } = getBestHandlePair(
    sourceNode,
    targetNode,
  );

  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX: sx,
    sourceY: sy,
    sourcePosition: sourcePos,
    targetX: tx,
    targetY: ty,
    targetPosition: targetPos,
  });

  const score = data?.score || parseFloat(label?.toString() || "0.5");
  const strokeWidth = style?.strokeWidth || 1 + score * 4;
  const stroke =
    style?.stroke ||
    (score > 0.7 ? "#2563eb" : score > 0.4 ? "#3b82f6" : "#93c5fd");

  const edgeStyle = {
    ...style,
    strokeWidth,
    stroke,
    transition: "stroke-width 0.3s, stroke 0.3s",
  };

  const isManual = data?.isManual;
  const isApplied = data?.isApplied;
  const isPreview = data?.isPreview;

  let sourceLabel = "";
  if (isManual) sourceLabel = "Ручний";
  else if (isApplied) sourceLabel = "Застосовано";
  else if (isPreview) sourceLabel = "Попередній";

  return (
    <>
      <path
        id={id}
        className="react-flow__edge-path"
        d={edgePath}
        markerEnd={markerEnd}
        style={edgeStyle}
      />
      <EdgeLabelRenderer>
        <div
          style={{
            position: "absolute",
            transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
            pointerEvents: "all",
          }}
          className="nodrag nopan flex flex-col items-center gap-1"
        >
          {label && (
            <div className="flex flex-col items-center">
              <button
                type="button"
                disabled={!onEdgeSelect}
                onClick={() => onEdgeSelect?.(id)}
                aria-label={`Відкрити пару ${source} та ${target}`}
                className="bg-white/90 px-1.5 py-0.5 rounded border border-blue-100 text-sm font-bold text-blue-700 shadow-sm backdrop-blur-sm"
              >
                {label}
              </button>
              {sourceLabel && (
                <div
                  className="text-[8px] font-black uppercase px-1 rounded mt-0.5 shadow-sm"
                  style={{
                    backgroundColor: isManual
                      ? "#10b981"
                      : isApplied
                        ? "#6366f1"
                        : isPreview
                          ? "#fbbf24"
                          : "#3b82f6",
                    color: isPreview || isManual ? "black" : "white",
                  }}
                >
                  {sourceLabel}
                </div>
              )}
            </div>
          )}
          {isPreview && onEdgeAccept && (
            <button
              className="w-5 h-5 bg-white border border-gray-200 rounded-full flex items-center justify-center text-green-600 shadow-sm hover:bg-green-50 hover:border-green-200 transition-all cursor-pointer group"
              onClick={(event) => {
                event.stopPropagation();
                onEdgeAccept?.(id);
              }}
              title="Прийняти цей зв’язок"
            >
              <Check
                size={10}
                strokeWidth={3}
                className="group-hover:scale-110 transition-transform"
              />
            </button>
          )}
          {onEdgeDelete && (
            <button
              className="w-5 h-5 bg-white border border-gray-200 rounded-full flex items-center justify-center text-red-500 shadow-sm hover:bg-red-50 hover:border-red-200 transition-all cursor-pointer group"
              onClick={(event) => {
                event.stopPropagation();
                if (window.confirm("Видалити цей зв’язок?")) {
                  onEdgeDelete?.(id);
                }
              }}
              title="Видалити зв’язок"
            >
              <X
                size={10}
                strokeWidth={3}
                className="group-hover:scale-110 transition-transform"
              />
            </button>
          )}
        </div>
      </EdgeLabelRenderer>
    </>
  );
};

export default SmartEdge;
