package server

import (
	"os"
	"path/filepath"
	"testing"
	"time"
)

// --ollama-host would save the TUI's address over the one in the repository's config.yaml.
func TestStartPassesTheOllamaAddressWithoutSavingIt(t *testing.T) {
	dir := t.TempDir()
	python := filepath.Join(dir, ".venv", "bin", "python")
	os.MkdirAll(filepath.Dir(python), 0o755)
	os.WriteFile(filepath.Join(dir, "server.py"), nil, 0o644)
	os.WriteFile(python, []byte("#!/bin/sh\necho \"$2 $3 $4 $AGENT_REASONING_OLLAMA_HOST\" > seen\n"), 0o755)

	NewManager(dir, 59123, time.Second, "http://10.0.0.7:11434").Start() // times out: nothing listens
	seen, _ := os.ReadFile(filepath.Join(dir, "seen"))
	if got, want := string(seen), "--port 59123  http://10.0.0.7:11434\n"; got != want {
		t.Errorf("server.py got %q, want %q", got, want)
	}
}

func TestPythonForPrefersProjectVenv(t *testing.T) {
	dir := t.TempDir()
	if got := pythonFor(dir); got != "python" {
		t.Fatalf("without a venv: got %q, want python", got)
	}

	venvPython := filepath.Join(dir, ".venv", "bin", "python")
	if err := os.MkdirAll(filepath.Dir(venvPython), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(venvPython, nil, 0o755); err != nil {
		t.Fatal(err)
	}
	if got := pythonFor(dir); got != venvPython {
		t.Fatalf("with a venv: got %q, want %q", got, venvPython)
	}
}
