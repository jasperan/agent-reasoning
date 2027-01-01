package ui

import (
	"fmt"
	"strings"

	"charm.land/lipgloss/v2"
)

// NodeStatus represents the state of a tree node.
type NodeStatus int

const (
	NodePending NodeStatus = iota
	NodeActive
	NodeDone
	NodePruned
	NodeError
)

var nodeStatusIcon = map[NodeStatus]string{
	NodePending: "○",
	NodeActive:  "●",
	NodeDone:    "✓",
	NodePruned:  "✗",
	NodeError:   "✗",
}

var nodeStatusStyle = map[NodeStatus]lipgloss.Style{
	NodePending: QuietStyle,
	NodeActive:  TextStyle,
	NodeDone:    SteelStyle,
	NodePruned:  FaintStyle,
	NodeError:   ErrorStyle,
}

// TreeGraphNode is a node in the tree.
type TreeGraphNode struct {
	Label       string
	Content     string
	Score       float64
	Status      NodeStatus
	Children    []*TreeGraphNode
	Highlighted bool
	Depth       int
}

// TreeGraph renders tree data structures with box-drawing characters.
type TreeGraph struct {
	root          *TreeGraphNode
	width, height int
}

func NewTreeGraph(root *TreeGraphNode, width, height int) *TreeGraph {
	return &TreeGraph{root: root, width: width, height: height}
}

// HighlightPath marks all ancestors from root to target as highlighted.
func (g *TreeGraph) HighlightPath(target *TreeGraphNode) {
	var mark func(node *TreeGraphNode) bool
	mark = func(node *TreeGraphNode) bool {
		if node == nil {
			return false
		}
		if node == target {
			node.Highlighted = true
			return true
		}
		for _, child := range node.Children {
			if mark(child) {
				node.Highlighted = true
				return true
			}
		}
		return false
	}
	mark(g.root)
}

// View renders the tree with box-drawing connectors.
func (g *TreeGraph) View() string {
	if g.root == nil {
		return ""
	}
	lines := g.renderNode(nil, g.root, "", true, true)
	if g.height > 0 && len(lines) > g.height {
		hidden := len(lines) - g.height
		lines = append(lines[:g.height], FaintStyle.Render(fmt.Sprintf("… %d more (truncated)", hidden)))
	}
	return strings.Join(lines, "\n")
}

// renderNode appends a node and its children. prefix holds the connectors of its ancestors.
func (g *TreeGraph) renderNode(lines []string, node *TreeGraphNode, prefix string, isLast, isRoot bool) []string {
	connector, continuation := "├── ", "│   "
	if isLast {
		connector, continuation = "└── ", "    "
	}
	if isRoot {
		connector, continuation = "", ""
	}

	style := nodeStatusStyle[node.Status]
	if node.Highlighted {
		style = AccentStyle
	}
	score := ""
	if node.Score > 0 {
		score = fmt.Sprintf("  %.2f", node.Score)
	}
	lead := prefix + connector
	label := node.Label
	if g.width > 0 {
		label = Clip(label, max(4, g.width-lipgloss.Width(lead)-2-len(score)))
	}
	lines = append(lines, LineStyle.Render(lead)+style.Render(nodeStatusIcon[node.Status]+" "+label+score))

	for i, child := range node.Children {
		lines = g.renderNode(lines, child, prefix+continuation, i == len(node.Children)-1, false)
	}
	return lines
}
