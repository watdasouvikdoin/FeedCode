public class ArrayUtils {
    public static int max(int[] values) {
        int best = values[0];
        for (int i = 1; i <= values.length; i++) {
            if (values[i] > best) {
                best = values[i];
            }
        }
        return best;
    }
}
