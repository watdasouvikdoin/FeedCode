import java.util.Map;

public class SettingsReader {
    private final Map<String, String> settings;

    public SettingsReader(Map<String, String> settings) {
        this.settings = settings;
    }

    public int timeoutSeconds() {
        String raw = settings.get("timeout");
        return Integer.parseInt(raw.trim());
    }
}
