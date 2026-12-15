"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getUser, LeaveRequest, User } from "../lib/api";

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(`${value}T00:00:00`));
}

function todayInputValue() {
  const date = new Date();
  const offset = date.getTimezoneOffset();
  return new Date(date.getTime() - offset * 60000).toISOString().slice(0, 10);
}

export default function Dashboard() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [requests, setRequests] = useState<LeaveRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [leaveType, setLeaveType] = useState("Annual");
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const data = await api<LeaveRequest[]>("/leave-requests/");
      setRequests(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load requests");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const sessionUser = getUser();
    if (!sessionUser) {
      router.replace("/");
      return;
    }
    setUser(sessionUser);
    load();
  }, [router]);

  const pending = useMemo(
    () => requests.filter((request) => request.status === "pending"),
    [requests],
  );

  async function createRequest(event: React.FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    setNotice("");
    try {
      await api<LeaveRequest>("/leave-requests/", {
        method: "POST",
        body: JSON.stringify({
          start_date: startDate,
          end_date: endDate,
          leave_type: leaveType,
          reason,
        }),
      });
      setStartDate("");
      setEndDate("");
      setReason("");
      setNotice("Leave request submitted.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not submit request");
    } finally {
      setSubmitting(false);
    }
  }

  async function decide(request: LeaveRequest, decision: "approved" | "rejected") {
    setError("");
    setNotice("");
    const note = window.prompt(
      decision === "approved"
        ? "Optional note for the employee"
        : "Optional reason for rejection",
      "",
    );
    if (note === null) return;

    try {
      await api<LeaveRequest>(`/leave-requests/${request.id}/decide/`, {
        method: "POST",
        body: JSON.stringify({ decision, manager_note: note }),
      });
      setNotice(`Request ${decision}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save decision");
    }
  }

  function logout() {
    localStorage.removeItem("leave_access");
    localStorage.removeItem("leave_refresh");
    localStorage.removeItem("leave_user");
    router.replace("/");
  }

  if (!user) return null;

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand"><span className="brand-mark small" aria-hidden="true">G</span> Grubbs Leave</div>
        <div className="account">
          <div><strong>{user.name}</strong><span>{user.role}</span></div>
          <button className="button ghost" type="button" onClick={logout}>Sign out</button>
        </div>
      </header>

      <div className="content">
        {notice && <div className="alert success" role="status">{notice}</div>}
        {error && <div className="alert error" role="alert">{error}</div>}

        {user.role === "employee" ? (
          <div className="employee-grid">
            <section className="panel request-panel" aria-labelledby="request-title">
              <p className="eyebrow">New request</p>
              <h1 id="request-title">Request time off</h1>
              <form onSubmit={createRequest}>
                <div className="field-row">
                  <div>
                    <label htmlFor="start">Start date</label>
                    <input id="start" type="date" min={todayInputValue()} value={startDate} onChange={(event) => setStartDate(event.target.value)} required />
                  </div>
                  <div>
                    <label htmlFor="end">End date</label>
                    <input id="end" type="date" min={startDate || todayInputValue()} value={endDate} onChange={(event) => setEndDate(event.target.value)} required />
                  </div>
                </div>
                <label htmlFor="type">Leave type</label>
                <select id="type" value={leaveType} onChange={(event) => setLeaveType(event.target.value)}>
                  <option>Annual</option>
                  <option>Personal</option>
                  <option>Medical</option>
                  <option>Unpaid</option>
                </select>
                <label htmlFor="reason">Reason <span className="optional">(optional)</span></label>
                <textarea id="reason" maxLength={500} value={reason} onChange={(event) => setReason(event.target.value)} placeholder="Add any useful context" />
                <button className="button primary" type="submit" disabled={submitting}>
                  {submitting ? "Submitting..." : "Submit request"}
                </button>
              </form>
            </section>

            <section className="panel" aria-labelledby="history-title">
              <div className="panel-heading">
                <div><p className="eyebrow">Your time off</p><h1 id="history-title">Request history</h1></div>
                <button className="icon-button" type="button" onClick={load} aria-label="Refresh requests">↻</button>
              </div>
              {loading ? <p className="muted">Loading requests...</p> : (
                <RequestList requests={requests} />
              )}
            </section>
          </div>
        ) : (
          <section className="manager-view" aria-labelledby="manager-title">
            <div className="panel-heading manager-heading">
              <div>
                <p className="eyebrow">Manager workspace</p>
                <h1 id="manager-title">Leave requests</h1>
              </div>
              <div className="count"><strong>{pending.length}</strong><span>pending</span></div>
            </div>
            {loading ? <p className="muted">Loading requests...</p> : (
              <div className="manager-table-wrap">
                <table>
                  <thead>
                    <tr><th>Employee</th><th>Dates</th><th>Type</th><th>Status</th><th><span className="sr-only">Actions</span></th></tr>
                  </thead>
                  <tbody>
                    {requests.map((request) => (
                      <tr key={request.id}>
                        <td><strong>{request.employee_name}</strong><span className="table-meta">{request.reason || "No reason provided"}</span></td>
                        <td><strong>{formatDate(request.start_date)}</strong>{request.start_date !== request.end_date && <span className="table-meta">to {formatDate(request.end_date)}</span>}</td>
                        <td>{request.leave_type}</td>
                        <td><StatusBadge status={request.status} /></td>
                        <td className="actions">
                          {request.status === "pending" ? (
                            <>
                              <button className="button approve" type="button" onClick={() => decide(request, "approved")}>Approve</button>
                              <button className="button reject" type="button" onClick={() => decide(request, "rejected")}>Reject</button>
                            </>
                          ) : <span className="table-meta">Reviewed</span>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {requests.length === 0 && <p className="empty">No leave requests have been submitted.</p>}
              </div>
            )}
          </section>
        )}
      </div>
    </main>
  );
}

function StatusBadge({ status }: { status: LeaveRequest["status"] }) {
  return <span className={`status ${status}`}>{status}</span>;
}

function RequestList({ requests }: { requests: LeaveRequest[] }) {
  if (requests.length === 0) {
    return <div className="empty"><strong>No requests yet</strong><span>Your submitted leave will appear here.</span></div>;
  }
  return (
    <div className="request-list">
      {requests.map((request) => (
        <article className="request-item" key={request.id}>
          <div className="request-date">
            <span>{formatDate(request.start_date)}</span>
            {request.start_date !== request.end_date && <small>to {formatDate(request.end_date)}</small>}
          </div>
          <div className="request-info">
            <strong>{request.leave_type}</strong>
            <span>{request.duration_days} day{request.duration_days === 1 ? "" : "s"}</span>
            {request.reason && <small>{request.reason}</small>}
            {request.manager_note && <small className="manager-note">Manager: {request.manager_note}</small>}
          </div>
          <StatusBadge status={request.status} />
        </article>
      ))}
    </div>
  );
}
