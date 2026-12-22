package com.secretsmanager.sdk;

public class ApiError extends RuntimeException {
  private final int status;
  private final Object data;

  public ApiError(int status, String message, Object data) {
    super(status + ": " + message);
    this.status = status;
    this.data = data;
  }

  public int getStatus() {
    return status;
  }

  public Object getData() {
    return data;
  }
}
