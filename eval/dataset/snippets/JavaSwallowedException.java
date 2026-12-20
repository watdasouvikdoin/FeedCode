import java.nio.file.Files;
import java.nio.file.Path;

public class ReportWriter {
    public void write(Path target, String content) {
        try {
            Files.writeString(target, content);
        } catch (Exception e) {
        }
    }
}
