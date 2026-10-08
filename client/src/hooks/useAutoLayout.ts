import { useCallback } from "react";
import {
  useReactFlow,
  Position,
} from "reactflow";
import dagre from "dagre";

const dagreGraph = new dagre.graphlib.Graph();
dagreGraph.setDefaultEdgeLabel(() => ({}));

const nodeWidth = 172;
const nodeHeight = 36;

export const useAutoLayout = () => {
  const { setNodes, setEdges, getNodes, getEdges, fitView } = useReactFlow();

  const onLayout = useCallback(
    (direction = "TB") => {
      const nodes = getNodes();
      const edges = getEdges();

      dagreGraph.setGraph({ rankdir: direction });

      nodes.forEach((node) => {
        dagreGraph.setNode(node.id, { width: nodeWidth, height: nodeHeight });
      });

      edges.forEach((edge) => {
        dagreGraph.setEdge(edge.source, edge.target);
      });

      dagre.layout(dagreGraph);

      const newNodes = nodes.map((node) => {
        const nodeWithPosition = dagreGraph.node(node.id);
        node.targetPosition = direction === "LR" ? Position.Left : Position.Top;
        node.sourcePosition =
          direction === "LR" ? Position.Right : Position.Bottom;

        node.position = {
          x: nodeWithPosition.x - nodeWidth / 2,
          y: nodeWithPosition.y - nodeHeight / 2,
        };

        return node;
      });

      setNodes(newNodes);
      setEdges(edges);

      setTimeout(() => fitView({ duration: 800 }), 0);
    },
    [setNodes, setEdges, getNodes, getEdges, fitView],
  );

  return { onLayout };
};
