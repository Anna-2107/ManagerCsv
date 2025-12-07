package org.example.model;

// Удалены все импорты lombok.*

public class Record {

    private String id;
    private String keyField;
    private String value;
    private String status;

    public Record() {
    }

    public Record(String id, String keyField, String value, String status) {
        this.id = id;
        this.keyField = keyField;
        this.value = value;
        this.status = status;
    }

    // --- Геттеры и Сеттеры (уникальные) ---

    // 3. Методы для поля 'id'
    public String getId() {
        return id;
    }

    public void setId(String id) {
        this.id = id;
    }

    // 4. Методы для поля 'keyField'
    public String getKeyField() {
        return keyField;
    }

    public void setKeyField(String keyField) {
        this.keyField = keyField;
    }

    // 5. Методы для поля 'value' (убраны дубликаты)
    public String getValue() {
        return value;
    }

    public void setValue(String value) {
        this.value = value;
    }

    // 6. Методы для поля 'status'
    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    // 7. Метод для форматирования CSV
    public String toCsvLine() {
        return String.join (",", id, keyField, value, status);
    }
}