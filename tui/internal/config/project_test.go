package config

import (
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestServerSettingsReachTheGatewayAddress(t *testing.T) {
	path := filepath.Join(t.TempDir(), "config.yaml")
	os.WriteFile(path, []byte("server:\n  port: 9137\n  auto_start: false\n  start_timeout: 25s\n"), 0o644)
	cfg := Load(path)
	if got, want := cfg.GatewayURL(), "http://localhost:9137"; got != want {
		t.Errorf("GatewayURL = %q, want %q", got, want)
	}
	if cfg.Server.AutoStart {
		t.Error("auto_start: false was ignored")
	}
	if got := cfg.StartTimeout(); got != 25*time.Second {
		t.Errorf("StartTimeout = %v, want 25s", got)
	}
}

func TestUseProjectOllama(t *testing.T) {
	dir := t.TempDir()
	os.WriteFile(filepath.Join(dir, "config.yaml"), []byte("ollama:\n  host: http://10.0.0.7:11434\n"), 0o644)

	cfg := DefaultConfig()
	cfg.UseProjectOllama(dir)
	if got, want := cfg.Ollama.URL, "http://10.0.0.7:11434"; got != want {
		t.Errorf("Ollama.URL = %q, want the project's %q", got, want)
	}

	cfg.Ollama.URL = "http://gpu-box:11434"
	cfg.UseProjectOllama(dir)
	if got, want := cfg.Ollama.URL, "http://gpu-box:11434"; got != want {
		t.Errorf("Ollama.URL = %q, want the TUI's own %q", got, want)
	}

	cfg = DefaultConfig()
	cfg.UseProjectOllama(t.TempDir())
	if got, want := cfg.Ollama.URL, DefaultConfig().Ollama.URL; got != want {
		t.Errorf("without a project config: Ollama.URL = %q, want %q", got, want)
	}
}
