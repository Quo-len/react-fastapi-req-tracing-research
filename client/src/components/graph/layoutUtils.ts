import { type Node, type Edge } from "reactflow";
import dagre from "dagre";
import * as d3 from "d3-force";

const nodeWidth = 200;
const nodeHeight = 80;

export const getDagreLayout = (
  nodes: Node[],
  edges: Edge[],
  direction = "TB",
) => {
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));
  dagreGraph.setGraph({ rankdir: direction, nodesep: 70, ranksep: 100 });

  nodes.forEach((node) => {
    const width = node.width || nodeWidth;
    const height = node.height || nodeHeight;
    dagreGraph.setNode(node.id, { width, height });
  });

  edges.forEach((edge) => {
    dagreGraph.setEdge(edge.source, edge.target);
  });

  dagre.layout(dagreGraph);

  const layoutedNodes = nodes.map((node) => {
    const nodeWithPosition = dagreGraph.node(node.id);
    const width = node.width || nodeWidth;
    const height = node.height || nodeHeight;

    node.position = {
      x: nodeWithPosition.x - width / 2,
      y: nodeWithPosition.y - height / 2,
    };

    return node;
  });

  return { nodes: layoutedNodes, edges };
};

export const getForceLayout = (nodes: Node[], edges: Edge[]) => {
  const simulationNodes = nodes.map((n) => ({
    ...n,
    x: n.position.x,
    y: n.position.y,
  }));
  type SimulationNode = (typeof simulationNodes)[number];
  type SimulationLink = d3.SimulationLinkDatum<SimulationNode>;
  const simulationLinks: SimulationLink[] = edges.map(({ source, target }) => ({
    source,
    target,
  }));

  const simulation = d3
    .forceSimulation<SimulationNode, SimulationLink>(simulationNodes)
    .force(
      "link",
      d3
        .forceLink<SimulationNode, SimulationLink>(simulationLinks)
        .id((node) => node.id)
        .distance(250),
    )
    .force("charge", d3.forceManyBody().strength(-1000))
    .force("center", d3.forceCenter(500, 400))
    .force("collide", d3.forceCollide().radius(140))
    .stop();

  for (let i = 0; i < 300; ++i) simulation.tick();

  const layoutedNodes = nodes.map((node, index) => {
    const simNode = simulationNodes[index];
    return {
      ...node,
      position: { x: simNode.x, y: simNode.y },
    };
  });

  const layoutedEdges = edges.map((e) => ({ ...e }));

  return { nodes: layoutedNodes, edges: layoutedEdges };
};
