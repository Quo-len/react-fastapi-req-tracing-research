import React, { useCallback, useState, useMemo } from "react";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  useReactFlow,
  ReactFlowProvider,
  Panel,
  type Node,
  type Edge,
  type Connection,
  addEdge as rfAddEdge,
  SelectionMode,
  ConnectionMode,
} from "reactflow";
import "reactflow/dist/style.css";
import { Layout, Cpu, Maximize, MousePointer2 } from "lucide-react";

import TraceableNode from "./graph/TraceableNode";
import SmartEdge from "./graph/SmartEdge";
import { getDagreLayout, getForceLayout } from "./graph/layoutUtils";

interface GraphProps {
  nodes: Node[];
  edges: Edge[];
  onConnect?: (connection: Connection) => void;
  onEdgeDelete?: (edgeId: string) => void;
  onEdgeAccept?: (edgeId: string) => void;
  readOnly?: boolean;
  onEdgeSelect?: (edgeId: string) => void;
}

const Flow: React.FC<GraphProps> = ({
  nodes: initialNodes,
  edges: initialEdges,
  onConnect: parentOnConnect,
  onEdgeDelete,
  onEdgeAccept,
  readOnly = false,
  onEdgeSelect,
}) => {
  const { fitView } = useReactFlow();
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(
    initialEdges.map((e) => ({
      ...e,
      type: "smart",
      data: { ...e.data, onEdgeDelete, onEdgeAccept, onEdgeSelect },
    })),
  );
  const [hoveredNodeText, setHoveredNodeText] = useState<string | null>(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });

  const nodeTypes = useMemo(() => ({ traceable: TraceableNode }), []);
  const edgeTypes = useMemo(() => ({ smart: SmartEdge }), []);

  const onLayout = useCallback(
    (type: "TB" | "LR" | "FORCE") => {
      let layouted;
      if (type === "FORCE") {
        layouted = getForceLayout([...nodes], [...edges]);
      } else {
        layouted = getDagreLayout([...nodes], [...edges], type);
      }
      setNodes([...layouted.nodes]);
      setEdges([...layouted.edges]);
      setTimeout(() => fitView({ duration: 800 }), 50);
    },
    [nodes, edges, setNodes, setEdges, fitView],
  );

  const onConnect = useCallback(
    (params: Connection) => {
      const alreadyExists = edges.some(
        (e) =>
          (e.source === params.source && e.target === params.target) ||
          (e.source === params.target && e.target === params.source),
      );

      if (alreadyExists) return;

      if (parentOnConnect) parentOnConnect(params);

      setEdges((eds) =>
        rfAddEdge(
          {
            ...params,
            type: "smart",
            label: "1.00",
            data: { onEdgeDelete, onEdgeAccept },
            animated: true,
          },
          eds,
        ),
      );
    },
    [setEdges, parentOnConnect, onEdgeDelete, onEdgeAccept, edges],
  );

  const onNodeMouseEnter = useCallback(
    (event: React.MouseEvent, node: Node) => {
      setHoveredNodeText(node.data.fullText || node.data.label);
      setTooltipPos({ x: event.clientX, y: event.clientY });
    },
    [],
  );

  const onNodeMouseMove = useCallback((event: React.MouseEvent) => {
    setTooltipPos({ x: event.clientX, y: event.clientY });
  }, []);

  const onNodeMouseLeave = useCallback(() => {
    setHoveredNodeText(null);
  }, []);

  return (
    <>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={readOnly ? undefined : onConnect}
        nodesConnectable={!readOnly}
        deleteKeyCode={readOnly ? null : "Backspace"}
        onEdgeClick={(_, edge) => onEdgeSelect?.(edge.id)}
        onNodeMouseEnter={onNodeMouseEnter}
        onNodeMouseMove={onNodeMouseMove}
        onNodeMouseLeave={onNodeMouseLeave}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        className="bg-gray-50"
        proOptions={{ hideAttribution: true }}
        minZoom={0.2}
        maxZoom={1.7}
        snapGrid={[10, 10]}
        snapToGrid={true}
        selectionOnDrag
        selectionMode={SelectionMode.Partial}
        connectionMode={ConnectionMode.Loose}
      >
        <Background />
        <Controls showInteractive={!readOnly} />
        <MiniMap />
        <Panel
          position="top-right"
          className="flex flex-wrap gap-2 bg-white/80 p-2 rounded-lg shadow-sm border border-gray-200 backdrop-blur-sm"
        >
          <button
            onClick={() => onLayout("TB")}
            className="bg-white p-2 rounded border border-gray-200 shadow-sm hover:bg-gray-100 flex items-center gap-1 text-[10px] font-bold uppercase tracking-tight transition-all"
          >
            <Layout size={12} className="rotate-180" /> Вертикально
          </button>
          <button
            onClick={() => onLayout("LR")}
            className="bg-white p-2 rounded border border-gray-200 shadow-sm hover:bg-gray-100 flex items-center gap-1 text-[10px] font-bold uppercase tracking-tight transition-all"
          >
            <Layout size={12} className="-rotate-90" /> Горизонтально
          </button>
          <button
            onClick={() => onLayout("FORCE")}
            className="bg-blue-600 text-white p-2 rounded border border-blue-700 shadow-sm hover:bg-blue-700 flex items-center gap-1 text-[10px] font-bold uppercase tracking-tight transition-all"
          >
            <Cpu size={12} /> Збалансовано
          </button>
          <button
            onClick={() => fitView({ duration: 800 })}
            className="bg-gray-800 text-white p-2 rounded border border-gray-900 shadow-sm hover:bg-black flex items-center gap-1 text-[10px] font-bold uppercase tracking-tight transition-all"
          >
            <Maximize size={12} /> Умістити
          </button>
        </Panel>
      </ReactFlow>

      {hoveredNodeText && (
        <div
          className="fixed z-[100] bg-gray-900 text-white p-3 rounded-lg shadow-xl max-w-xs text-xs pointer-events-none animate-in fade-in zoom-in duration-150 border border-gray-700"
          style={{
            left: tooltipPos.x + 15,
            top: tooltipPos.y + 15,
          }}
        >
          <div className="font-bold text-blue-400 mb-1 flex items-center gap-1">
            <MousePointer2 size={10} /> Зміст вимоги:
          </div>
          {hoveredNodeText}
        </div>
      )}
    </>
  );
};

const Graph: React.FC<GraphProps> = (props) => {
  const layout = useMemo(() => {
    const focus = props.nodes.find((n) => n.data.focused);
    if (focus) {
      const neighbors = props.nodes.filter((n) => n.id !== focus.id);
      return {
        nodes: props.nodes.map((n) => {
          const angle =
            (2 * Math.PI * neighbors.findIndex((other) => other.id === n.id)) /
            Math.max(1, neighbors.length);
          return {
            ...n,
            type: "traceable",
            position:
              n.id === focus.id
                ? { x: 350, y: 170 }
                : {
                    x: 350 + 290 * Math.cos(angle),
                    y: 170 + 135 * Math.sin(angle),
                  },
          };
        }),
        edges: props.edges,
      };
    }
    return getDagreLayout(
      props.nodes.map((n) => ({ ...n, type: "traceable" })),
      props.edges.map((e) => ({ ...e })),
    );
  }, [props.nodes, props.edges]);
  return (
    <div
      style={{
        width: "100%",
        height: "420px",
        border: "1px solid #e5e7eb",
        borderRadius: "12px",
        overflow: "hidden",
        boxShadow: "inset 0 2px 4px 0 rgb(0 0 0 / 0.05)",
      }}
    >
      <ReactFlowProvider>
        <Flow
          key={JSON.stringify([props.nodes, props.edges])}
          {...props}
          nodes={layout.nodes}
          edges={layout.edges}
        />
      </ReactFlowProvider>
    </div>
  );
};

export default Graph;
