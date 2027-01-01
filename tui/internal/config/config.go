package config

import (
	"fmt"
	"os"
	"path/filepath"
	"time"

	"gopkg.in/yaml.v3"
)

type ServerConfig struct {
	Port         int    `yaml:"port"`
	AutoStart    bool   `yaml:"auto_start"`
	StartTimeout string `yaml:"start_timeout"`
}

type OllamaConfig struct {
	URL string `yaml:"url"`
}

type DefaultsConfig struct {
	Model         string `yaml:"model"`
	Visualization bool   `yaml:"visualization"`
}

type UIConfig struct {
	SidebarWidth int    `yaml:"sidebar_width"`
	ColorTheme   string `yaml:"color_theme"`
	MetricsBar   bool   `yaml:"metrics_bar"`
}

type SessionsConfig struct {
	AutoSave  bool   `yaml:"auto_save"`
	Directory string `yaml:"directory"`
}

type Config struct {
	Server   ServerConfig   `yaml:"server"`
	Ollama   OllamaConfig   `yaml:"ollama"`
	Defaults DefaultsConfig `yaml:"defaults"`
	UI       UIConfig       `yaml:"ui"`
	Sessions SessionsConfig `yaml:"sessions"`
}

func DefaultConfig() Config {
	return Config{
		Server: ServerConfig{
			Port:         8080,
			AutoStart:    true,
			StartTimeout: "10s",
		},
		Ollama: OllamaConfig{
			URL: "http://localhost:11434",
		},
		Defaults: DefaultsConfig{
			Model:         "qwen3.5:4b",
			Visualization: true,
		},
		UI: UIConfig{
			SidebarWidth: 22,
			ColorTheme:   "default",
			MetricsBar:   true,
		},
		Sessions: SessionsConfig{
			AutoSave:  true,
			Directory: "data/sessions",
		},
	}
}

// GatewayURL is where the gateway listens.
func (c Config) GatewayURL() string {
	return fmt.Sprintf("http://localhost:%d", c.Server.Port)
}

// StartTimeout is how long the gateway may take to start.
func (c Config) StartTimeout() time.Duration {
	if d, err := time.ParseDuration(c.Server.StartTimeout); err == nil && d > 0 {
		return d
	}
	return 10 * time.Second
}

// SessionsDir resolves the sessions directory against the project directory.
func (c Config) SessionsDir(projectDir string) string {
	if filepath.IsAbs(c.Sessions.Directory) {
		return c.Sessions.Directory
	}
	return filepath.Join(projectDir, c.Sessions.Directory)
}

// UseProjectOllama takes the Ollama address from the project's config.yaml, which the
// gateway and the Python CLI read, unless the TUI's own config names another one.
func (c *Config) UseProjectOllama(projectDir string) {
	if c.Ollama.URL != DefaultConfig().Ollama.URL {
		return
	}
	var project struct {
		Ollama struct {
			Host string `yaml:"host"`
		} `yaml:"ollama"`
	}
	data, err := os.ReadFile(filepath.Join(projectDir, "config.yaml"))
	if err == nil && yaml.Unmarshal(data, &project) == nil && project.Ollama.Host != "" {
		c.Ollama.URL = project.Ollama.Host
	}
}

func Load(path string) Config {
	cfg := DefaultConfig()
	data, err := os.ReadFile(path)
	if err != nil {
		return cfg
	}
	if err := yaml.Unmarshal(data, &cfg); err != nil {
		fmt.Fprintf(os.Stderr, "Some settings in %s are not used: %v\n", path, err)
	}
	return cfg
}
