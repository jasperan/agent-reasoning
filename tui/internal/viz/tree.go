package viz

import (
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

// TreeViz renders ToT and MCTS node events as a tree, with the path that led to the
// answer highlighted and the text of its last thought below.
type TreeViz struct {
	root          *ui.TreeGraphNode
	nodes         map[string]*ui.TreeGraphNode
	best          *ui.TreeGraphNode
	newest        *ui.TreeGraphNode
	answer        string
	draft         string // the answer while it is being written
	width, height int
}

func NewTreeViz(width, height int) Visualizer {
	return &TreeViz{
		nodes:  make(map[string]*ui.TreeGraphNode),
		width:  width,
		height: height,
	}
}

func (v *TreeViz) Reset() {
	*v = TreeViz{nodes: make(map[string]*ui.TreeGraphNode), width: v.width, height: v.height}
}

func (v *TreeViz) SetSize(width, height int) {
	v.width, v.height = width, height
}

func (v *TreeViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "query":
		v.root = &ui.TreeGraphNode{Label: headline(getString(event.Data, "content")), Status: ui.NodeDone}

	case "node", "mcts_node":
		id := getString(event.Data, "id")
		if id == "" {
			return
		}
		node, known := v.nodes[id]
		if !known {
			node = &ui.TreeGraphNode{Status: ui.NodeActive}
			v.nodes[id] = node
			v.attach(node, event)
		}
		node.Content = getString(event.Data, "content")
		node.Label = headline(node.Content)
		node.Score = getFloat(event.Data, "score")
		node.Depth = getInt(event.Data, "depth")
		v.newest = node
		switch {
		case getBool(event.Data, "is_pruned"):
			node.Status = ui.NodePruned
		case getBool(event.Data, "is_best"):
			node.Status = ui.NodeDone
			v.highlight(node)
		}

	case "text":
		if text := getString(event.Data, "content"); v.best != nil && !isBanner(text) {
			v.draft += text
		}

	case "final":
		v.answer = getString(event.Data, "content")
		if v.best != nil {
			return
		}
		var best *ui.TreeGraphNode
		for _, n := range v.nodes {
			if best == nil || n.Score > best.Score || n.Score == best.Score && n.Depth > best.Depth {
				best = n
			}
		}
		if best != nil {
			v.highlight(best)
		}
	}
}

// attach hangs a new node from its parent. Nodes without one hang from the question;
// MCTS sends the question itself as its first node.
func (v *TreeViz) attach(node *ui.TreeGraphNode, event client.StructuredEvent) {
	if v.root == nil || event.EventType == "mcts_node" && len(v.nodes) == 1 {
		v.root = node
		node.Status = ui.NodeDone
		return
	}
	parent, ok := v.nodes[getString(event.Data, "parent_id")]
	if !ok {
		parent = v.root
	}
	parent.Children = append(parent.Children, node)
}

func (v *TreeViz) highlight(node *ui.TreeGraphNode) {
	v.best = node
	ui.NewTreeGraph(v.root, v.width, v.height).HighlightPath(node)
}

func (v *TreeViz) View() string {
	if v.root == nil || len(v.nodes) == 0 {
		return waiting("tree nodes")
	}
	room := v.height
	var detail string
	if v.answer != "" {
		detail = answerSection(v.answer, v.width)
	} else if v.draft != "" {
		detail = draftSection(v.draft, v.width, 8)
	} else if v.newest != nil {
		_, text, _ := strings.Cut(strings.TrimSpace(v.newest.Content), "\n")
		body := ui.MarkdownBlock(text, max(1, v.width-2), ui.QuietStyle)
		detail = section("Latest thought", v.newest.Label, "", body[:min(len(body), 5)], v.width, true)
	}
	if detail != "" {
		room = max(5, v.height-strings.Count(detail, "\n")-3)
	}
	tree := ui.NewTreeGraph(v.root, v.width, room).View()
	if detail == "" {
		return tree
	}
	return tree + "\n\n" + detail
}
