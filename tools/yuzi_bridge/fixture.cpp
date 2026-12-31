// Generate only synthetic pocket records with the real firmware encoder.
#include "pocket_log.h"
#include <cassert>
int main() {
    pocket::Store disk(".");
    pocket::Items items;
    assert(disk.load(items) && items.empty());
    items.push_back({"明天开会",pocket::Today,true});
    items.push_back({"鱼籽速记",pocket::Quick});
    assert(disk.save(items,524288));
    items[0].done=true;
    items.push_back({"测试待办",pocket::Later});
    assert(disk.save(items,524288));
}
