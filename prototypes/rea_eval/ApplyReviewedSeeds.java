// Apply idempotent reviewed labels from a hercules-ghidra-seeds-v1 JSON file.
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.symbol.Symbol;
import java.io.FileReader;

public class ApplyReviewedSeeds extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) throw new IllegalArgumentException("expected one seed JSON path");
        JsonObject seed = JsonParser.parseReader(new FileReader(args[0])).getAsJsonObject();
        if (!"hercules-ghidra-seeds-v1".equals(seed.get("schema").getAsString()))
            throw new IllegalArgumentException("unsupported seed schema");
        String module = seed.get("module").getAsString();
        String baseText = seed.get("image_base").getAsString();
        long seedBase = Long.parseUnsignedLong(baseText.substring(2), 16);
        if (currentProgram.getImageBase().getOffset() != seedBase)
            throw new IllegalArgumentException("ImageBase mismatch for " + module);
        JsonArray labels = seed.getAsJsonArray("labels");
        int landed = 0;
        for (JsonElement element : labels) {
            monitor.checkCancelled();
            JsonObject item = element.getAsJsonObject();
            long va = item.get("va").getAsString().startsWith("0x")
                ? Long.parseUnsignedLong(item.get("va").getAsString().substring(2), 16)
                : Long.parseLong(item.get("va").getAsString());
            Address address = toAddr(va);
            if (!currentProgram.getMemory().contains(address))
                throw new IllegalArgumentException("seed address outside memory: " + item.get("name"));
            String name = item.get("name").getAsString();
            boolean found = false;
            for (Symbol symbol : currentProgram.getSymbolTable().getSymbols(address)) {
                if (name.equals(symbol.getName())) { found = true; break; }
            }
            if (!found) createLabel(address, name, false);
            found = false;
            for (Symbol symbol : currentProgram.getSymbolTable().getSymbols(address)) {
                if (name.equals(symbol.getName())) { found = true; break; }
            }
            if (!found) throw new IllegalStateException("label failed to land: " + name);
            String comment = item.get("id").getAsString() + " | " +
                item.get("status").getAsString() + " | " + item.get("source").getAsString();
            setPlateComment(address, comment);
            landed++;
        }
        println("GH1_VERIFY module=" + module + " labels=" + landed + " image=" + currentProgram.getName());
    }
}
