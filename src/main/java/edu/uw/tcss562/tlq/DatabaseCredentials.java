package edu.uw.tcss562.tlq;

/** Database credentials deliberately have no value-bearing string representation. */
final class DatabaseCredentials {
    final String username;
    final String password;

    DatabaseCredentials(String username, String password) {
        this.username = username;
        this.password = password;
    }

    @Override public String toString() { return "DatabaseCredentials[REDACTED]"; }
}
