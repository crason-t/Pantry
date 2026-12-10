const envName = import.meta.env.VITE_ENV_NAME;

/**
 * Marks which named environment this tab is showing. Several environments
 * run the same UI on different ports, so without this they're impossible to
 * tell apart. Renders nothing for plain local dev.
 */
export function EnvBadge() {
  if (!envName || envName === "dev") {
    return null;
  }
  return (
    <div className="env-badge" aria-label={`Environment: ${envName}`}>
      {envName}
    </div>
  );
}

/**
 * A large "SANDBOX" label across the top-left of every page in the capsule
 * test environments, so a throwaway test tab is never mistaken for real
 * work. Silver (staging) and plain local dev don't show it.
 */
export function SandboxLabel() {
  if (!envName?.startsWith("capsule")) {
    return null;
  }
  return (
    <div className="sandbox-label" role="note" aria-label={`Sandbox environment: ${envName}`}>
      SANDBOX
    </div>
  );
}
