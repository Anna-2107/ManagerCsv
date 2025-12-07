package org.example.service;

import org.example.model.Record;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockMultipartFile;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

public class RecordServiceTest {

    private RecordService recordService;
    private static final String TEST_FILE_NAME = "records.csv";

    // -----------------------------------------------------------------
    @BeforeEach
    void setUP() throws IOException {
        Files.deleteIfExists(Paths.get(TEST_FILE_NAME));

        recordService = new RecordService();
    }
    // -----------------------------------------------------------------

    @Test
    void testSaveAllFromFile_shouldAppendAllRecords() throws IOException {
        String csvContent = "KeyField,Value\n" +
                "TestKey1,Value100\n" +
                "TestKey2,Value200";

        MockMultipartFile file = new MockMultipartFile(
                "file", "upload.csv", "text/csv",
                csvContent.getBytes(StandardCharsets.UTF_8)
        );
        List<Record> addedRecords = recordService.saveAllFromFile(file);

        // Assertions для добавленных записей
        assertEquals(2, addedRecords.size());
        assertEquals("TestKey1", addedRecords.get(0).getKeyField());
        assertNotNull(addedRecords.get(0).getId());

        // Проверка, что записи ДОБАВИЛИСЬ в файл (заголовок + 2 записи = 3 строки)
        Long finalLineCount = Files.lines(Paths.get(TEST_FILE_NAME)).count();
        assertEquals(3, finalLineCount);
    }
    // -----------------------------------------------------------------

    @Test
    void testFindAll_shouldReturnAllData() throws IOException {
        String csvContent = "KeyField,Value\n" +
                "A,10\n" +
                "B,20";
        MockMultipartFile file = new MockMultipartFile(
                "file", "upload.csv", "text/csv",
                csvContent.getBytes(StandardCharsets.UTF_8)
        );
        recordService.saveAllFromFile(file);

        List<Record> allRecords = recordService.findAll();

        assertEquals(2, allRecords.size());
        assertEquals("A", allRecords.get(0).getKeyField());
        assertEquals("20", allRecords.get(1).getValue());
    }

    // -----------------------------------------------------------------

    @Test
    void testSaveAllFromFile_shouldHandleEmptyFile() throws IOException {
        // Тестируем, что если данные для записей пустые, appendRecordsToFile не вызывается.
        String csvContent = "KeyField,Value\n";
        MockMultipartFile emptyDataFile = new MockMultipartFile(
                "file", "empty.csv", "text/csv",
                csvContent.getBytes(StandardCharsets.UTF_8)
        );

        List<Record> addedRecords = recordService.saveAllFromFile(emptyDataFile);

        assertEquals(0, addedRecords.size());
        // Файл должен содержать только заголовок (1 строка)
        long finalLineCount = Files.lines(Paths.get(TEST_FILE_NAME)).count();
        assertEquals(1, finalLineCount);
    }

    // -----------------------------------------------------------------
    // Покрывает ветку конструктора: если файл НЕ существует, он должен быть создан (if-блок).
    @Test
    void testConstructor_shouldCreateFileOnStart() throws IOException {
        Files.deleteIfExists(Paths.get(TEST_FILE_NAME));

        RecordService newServiceInstance = new RecordService();

        assertTrue(Files.exists(Paths.get(TEST_FILE_NAME)));
        long lineCount = Files.lines(Paths.get(TEST_FILE_NAME)).count();
        assertEquals(1, lineCount);
    }

    // -----------------------------------------------------------------
    // НОВЫЙ ТЕСТ: Покрывает ветку конструктора: если файл УЖЕ существует (else-блок).
    @Test
    void testConstructor_skipFileCreation() throws IOException {
        // Arrange: Файл уже создан в @BeforeEach. Добавим в него данные, чтобы проверить,
        // что конструктор их не затирает.
        Files.write(Paths.get(TEST_FILE_NAME), "A,B,C,D\n".getBytes(StandardCharsets.UTF_8), java.nio.file.StandardOpenOption.APPEND);
        long initialLineCount = Files.lines(Paths.get(TEST_FILE_NAME)).count(); // Должно быть 2

        // Act: Вызываем конструктор снова (он должен увидеть файл и ничего не делать).
        RecordService testService = new RecordService();

        // Assert: Проверяем, что файл остался нетронутым (ветка if пропущена).
        long finalLineCount = Files.lines(Paths.get(TEST_FILE_NAME)).count();
        assertEquals(initialLineCount, finalLineCount); // Должно быть 2
    }
    // -----------------------------------------------------------------

    @Test
    void testSaveAllFromFile_shouldThrowExceptionOnReadFailure() {
        // Тестирует try-catch блок в методе parseCsv.
        MockMultipartFile badFile = new MockMultipartFile(
                "file", "bad.csv", "text/csv", new byte[]{}
        ) {
            @Override
            public java.io.InputStream getInputStream() throws IOException {
                // Имитируем ошибку при чтении файла
                throw new IOException("Simulated Read Error");
            }
        };

        assertThrows(IOException.class, () -> {
            recordService.saveAllFromFile(badFile);
        });
    }

    // -----------------------------------------------------------------
    // ТЕСТ: Покрывает try-catch блок в методе findAll (когда файл недоступен).
    @Test
    void testFindAll_shouldThrowExceptionOnReadFailure() {
        // Удаляем файл, чтобы Files.newBufferedReader выбросил IOException.
        try {
            Files.deleteIfExists(Paths.get(TEST_FILE_NAME));
        } catch (IOException e) {
            // Игнорируем ошибку удаления.
        }

        // Проверяем, что findAll() пробросит IOException.
        assertThrows(IOException.class, () -> {
            recordService.findAll();
        });
    }

    @Test
    void testFindAll_shouldHandleNoRecords() throws IOException {
        // Arrange: Убеждаемся, что файл содержит только заголовок.
        // Это гарантирует @BeforeEach: он удаляет файл и создает новый (с заголовком).
        long initialLineCount = Files.lines(Paths.get(TEST_FILE_NAME)).count();
        assertEquals(1, initialLineCount);

        // Act: Читаем файл
        List<Record> records = recordService.findAll();

        // Assert: Список должен быть пустым, что покрывает условие,
        // где for-loop не выполняется (0 итераций).
        assertTrue(records.isEmpty());
        assertEquals(0, records.size());
    }


}