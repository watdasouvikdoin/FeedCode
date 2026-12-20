public class AccessPolicy {
    public boolean canDelete(String role, boolean isOwner) {
        if (role == "admin") {
            return true;
        }
        return isOwner;
    }
}
