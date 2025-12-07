package org.example.service;

import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVParser;
import org.apache.commons.csv.CSVRecord;
import org.example.model.Record;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

import static org.apache.commons.csv.CSVFormat.DEFAULT;

@Service
public class RecordService {

    private static final String FILE_PATH = "records.csv";
    private static final String[] HEADERS = {"ID", "KeyField", "Value", "Status"};

    private final Object fileLock = new Object();

    public RecordService() throws IOException {
        Path path = Paths.get(FILE_PATH);
        if (!Files.exists(path)) {
            Files.write(path, (String.join(",", HEADERS) + "\n").getBytes(StandardCharsets.UTF_8), StandardOpenOption.CREATE_NEW);

        }
    }

    // -----------------------------------------------------------------

    public List<Record> saveAllFromFile(MultipartFile file) throws IOException {
        List<Record> newRecords = parseCsv(file);

        synchronized (fileLock) {
            if (!newRecords.isEmpty()) {
                appendRecordsToFile(newRecords);
            }

            return newRecords;
        }
    }
        // -----------------------------------------------------------------


        public List<Record> findAll() throws IOException {

            synchronized (fileLock) {
                try (Reader reader = Files.newBufferedReader(Paths.get(FILE_PATH))) {

                    CSVParser parser = new CSVParser(reader, DEFAULT.withHeader(HEADERS).withSkipHeaderRecord());

                    List<Record> records = new ArrayList<>();
                    for (CSVRecord csvRecord : parser) {

                        records.add(new Record(
                                csvRecord.get("ID"),
                                csvRecord.get("KeyField"),
                                csvRecord.get("Value"),
                                csvRecord.get("Status")
                        )
                        );
                    }
                    return records;
                }
            }
        }

        private void appendRecordsToFile (List<Record>records) throws IOException {

            String dataToWrite = records.stream()
                    .map(Record::toCsvLine)
                    .collect(Collectors.joining("\n")) + "\n";


        Files.write(
                Paths.get(FILE_PATH),
                dataToWrite.getBytes(StandardCharsets.UTF_8),
                StandardOpenOption.APPEND
        );
    }

// -----------------------------------------------------------------

private List<Record> parseCsv(MultipartFile file) throws IOException {
    try (Reader reader = new InputStreamReader(file.getInputStream(), StandardCharsets.UTF_8)) {

        CSVParser parser = new CSVParser(reader, DEFAULT.withHeader().withIgnoreHeaderCase().withTrim());

        List<Record> records = new ArrayList<>();
        for (CSVRecord csvRecord : parser) {
            records.add(new Record(
                    UUID.randomUUID().toString(),
                    csvRecord.get("0"),
                    csvRecord.get("1"),
                    "ACTIVE"
            )
            );
        }
        return records;
        }
    }
}
