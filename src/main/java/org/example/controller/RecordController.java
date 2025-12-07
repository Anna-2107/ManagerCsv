package org.example.controller;

import org.example.model.Record;
import org.example.service.RecordService;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.bind.annotation.RequestParam;

import java.io.IOException; // Для обработки ошибок ввода/вывода
import java.util.List;

@RestController
@RequestMapping("/api/csv")
public class RecordController {

    private final RecordService recordService;

    // Конструктор для внедрения зависимости (DI)
    public RecordController(RecordService recordService) {
        this.recordService = recordService;
    }

    /**
     * POST: Эндпоинт для загрузки CSV-файла и добавления записей
     */
    @PostMapping("/upload")
    // @RequestParam("file"): Извлекает загруженный файл из запроса form-data
    public ResponseEntity<String> uploadCsvFile(@RequestParam("file") MultipartFile file) throws IOException {

        if (file.isEmpty()) {
            return ResponseEntity.status(HttpStatus.BAD_REQUEST).body("Загрузите непустой файл.");
        }


        List<Record> addedRecords = recordService.saveAllFromFile(file);

        return ResponseEntity.status(HttpStatus.OK).body(
                String.format("Файл обработан. Добавлено записей: %d.", addedRecords.size())
        );
    }

    /**
     * GET: Просмотр всех записей
     */
    @GetMapping
    public List<Record> getAllRecords() throws IOException {
        // Делегируем чтение Сервису
        return recordService.findAll();
    }
}